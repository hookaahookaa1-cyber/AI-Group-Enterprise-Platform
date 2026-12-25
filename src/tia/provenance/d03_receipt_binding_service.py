"""Trusted, read-only D03 receipt acquisition for TIA commercial analysis.

The service accepts only TIA-owned EvidenceItems and a TIA request already
resolved by the application boundary. It reads D03 through its authorized
application-service ports and never accepts caller-supplied D03 records or
receipts.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict

from group_foundation.models import Scope
from tia.agents.d03_evidence_readback import (
    D03EvidenceReadBackRequest,
    D03ResearchEvidenceReadBackAdapter,
)
from tia.agents.task_payload_provenance import UNPAID_EXTERNAL_MODEL_DESTINATION
from tia.evidence.models import EvidenceItem
from tia.requests.models import TradeRequest
from tia.research_integration.contracts import (
    D03EvidenceStatus,
    ResearchEvidenceReference,
    ResearchProjectReference,
    ResearchReadOutcome,
    ResearchReadPage,
    ResearchSourceMetadata,
)

from .d03_receipt_binding import (
    TIAEvidenceD03ReceiptBinding,
    build_tia_evidence_d03_receipt_binding,
)


class TIAEvidenceD03ReceiptBindingReadError(RuntimeError):
    """D03 cannot prove one exact current evidence/source/byte-read snapshot."""


def _binding_id(
    tia_evidence: EvidenceItem,
    d03_evidence: ResearchEvidenceReference,
    d03_project: ResearchProjectReference,
    receipt,
    request_id: str,
    request_version: int,
    project_link,
) -> str:
    identity = {
        "profile": "tia-d03-receipt-binding-v1",
        "tia_request_id": request_id,
        "tia_request_version": request_version,
        "tia_project_link_id": project_link.link_id,
        "scope": {
            "group_id": tia_evidence.scope.group_id,
            "company_id": tia_evidence.scope.company_id,
            "business_id": tia_evidence.scope.business_id,
        },
        "tia_evidence_id": tia_evidence.evidence_id,
        "d03_evidence_id": d03_evidence.evidence_id,
        "d03_evidence_version": d03_evidence.version,
        "d03_project_id": d03_project.project_id,
        "d03_project_version": d03_project.project_version,
        "d03_source_id": d03_evidence.source_id,
        "d03_source_record_version": receipt.source_version,
        "document_ref": receipt.document_ref,
        "content_hash": receipt.content_hash,
        "size_bytes": receipt.size_bytes,
        "storage_verifier_id": receipt.storage_verifier_id,
        "purpose": receipt.purpose,
        "destination_class": receipt.destination_class,
        "verified_at": receipt.verified_at.isoformat(),
        "verification_ref": receipt.verification_ref,
        "policy_verification_ref": receipt.policy_verification_ref,
        "transfer_authorization_ref": receipt.transfer_authorization_ref,
    }
    canonical = json.dumps(
        identity, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    return "TIA-D03-BIND-" + hashlib.sha256(canonical).hexdigest()[:32].upper()


class TIAEvidenceD03ReceiptBindingReadService:
    """Build exact immutable bindings from D03 authorized read-back evidence."""

    _PURPOSE = "TIA commercial analysis D03 evidence receipt verification"
    _MAX_EVIDENCE = 50
    _MAX_PAGES = 100
    _PAGE_SIZE = 100

    def __init__(
        self,
        *,
        research_read_port,
        evidence_readback: D03ResearchEvidenceReadBackAdapter,
        project_links,
    ) -> None:
        if not callable(getattr(research_read_port, "read_active_project", None)):
            raise TypeError("D03 active-project read port is required")
        if not callable(getattr(research_read_port, "list_project_evidence", None)):
            raise TypeError("D03 project-evidence read port is required")
        if not callable(getattr(research_read_port, "list_approved_sources", None)):
            raise TypeError("D03 approved-source read port is required")
        if not callable(getattr(evidence_readback, "read_and_verify_evidence_objects", None)):
            raise TypeError("D03 typed evidence byte-read adapter is required")
        if not callable(getattr(project_links, "get_for_request", None)) or not callable(
            getattr(project_links, "list_for_request", None)
        ):
            raise TypeError("TIA immutable D03 project-link repository with request history is required")
        self._d03 = research_read_port
        self._readback = evidence_readback
        self._links = project_links

    def prepare(
        self,
        context,
        *,
        request: TradeRequest,
        tia_evidence: tuple[EvidenceItem, ...],
        correlation_id: str,
    ) -> tuple[TIAEvidenceD03ReceiptBinding, ...]:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a TIA TradeRequest")
        if not isinstance(tia_evidence, tuple) or not 1 <= len(tia_evidence) <= self._MAX_EVIDENCE:
            raise ValueError("one to fifty exact TIA evidence records are required")
        if any(not isinstance(item, EvidenceItem) or item.scope != request.scope for item in tia_evidence):
            raise TIAEvidenceD03ReceiptBindingReadError("TIA evidence must match the exact request Business scope")
        if len({item.evidence_id for item in tia_evidence}) != len(tia_evidence):
            raise TIAEvidenceD03ReceiptBindingReadError("duplicate TIA evidence identities are not allowed")
        if not isinstance(correlation_id, str) or not correlation_id.strip() or len(correlation_id.encode("utf-8")) > 128:
            raise ValueError("correlation_id must contain 1–128 UTF-8 bytes")
        if context is None:
            raise ValueError("Foundation TrustedRequestContext is required")

        request_links = self._links.list_for_request(
            request_id=request.request_id,
            scope=request.scope,
        )
        if not request_links:
            return ()
        if request_links[0].request_version != request.version:
            raise TIAEvidenceD03ReceiptBindingReadError(
                "TIA request has a stale D03 project link; a current request-version link is required"
            )
        link = self._links.get_for_request(
            request_id=request.request_id,
            request_version=request.version,
            scope=request.scope,
        )
        if link is None:
            raise TIAEvidenceD03ReceiptBindingReadError(
                "TIA request history contains a D03 link but no exact current request-version link"
            )

        project_page = self._d03.read_active_project(
            context,
            scope=request.scope,
            purpose=self._PURPOSE,
            correlation_id=correlation_id,
            project_id=link.project_id,
        )
        if (
            not isinstance(project_page, ResearchReadPage)
            or project_page.scope != request.scope
            or project_page.outcome is not ResearchReadOutcome.COMPLETE
            or len(project_page.items) != 1
            or not isinstance(project_page.items[0], ResearchProjectReference)
            or project_page.items[0].status != "active"
            or project_page.items[0].project_id != link.project_id
            or project_page.items[0].project_version != link.project_version
        ):
            raise TIAEvidenceD03ReceiptBindingReadError(
                "D03 active project does not match the exact immutable TIA request/project link"
            )
        project = project_page.items[0]

        d03_evidence = self._collect_pages(
            lambda cursor: self._d03.list_project_evidence(
                context,
                scope=request.scope,
                purpose=self._PURPOSE,
                correlation_id=correlation_id,
                project_id=project.project_id,
                cursor=cursor,
                page_size=self._PAGE_SIZE,
            ),
            scope=request.scope,
        )
        if any(not isinstance(item, ResearchEvidenceReference) for item in d03_evidence):
            raise TIAEvidenceD03ReceiptBindingReadError("D03 returned a non-evidence record")
        if any(
            item.scope != request.scope or item.project_id != project.project_id
            for item in d03_evidence
        ):
            raise TIAEvidenceD03ReceiptBindingReadError("D03 evidence escaped the exact active project and Business scope")
        if len({item.evidence_id for item in d03_evidence}) != len(d03_evidence):
            raise TIAEvidenceD03ReceiptBindingReadError("D03 returned duplicate evidence identities")

        by_url: dict[str, list[ResearchEvidenceReference]] = defaultdict(list)
        for item in d03_evidence:
            by_url[item.source_url].append(item)
        matched: list[tuple[EvidenceItem, ResearchEvidenceReference]] = []
        for tia_item in tia_evidence:
            candidates = by_url.get(tia_item.source_url, [])
            if not candidates:
                continue
            if len(candidates) != 1:
                raise TIAEvidenceD03ReceiptBindingReadError(
                    "TIA source URL maps to multiple D03 evidence versions; exact binding is ambiguous"
                )
            d03_item = candidates[0]
            if d03_item.status is D03EvidenceStatus.REJECTED:
                raise TIAEvidenceD03ReceiptBindingReadError("Rejected D03 evidence cannot be bound to a calculation input")
            matched.append((tia_item, d03_item))
        if not matched:
            return ()

        approved_sources = self._collect_pages(
            lambda cursor: self._d03.list_approved_sources(
                context,
                scope=request.scope,
                purpose=self._PURPOSE,
                correlation_id=correlation_id,
                cursor=cursor,
                page_size=self._PAGE_SIZE,
            ),
            scope=request.scope,
        )
        if any(
            not isinstance(item, ResearchSourceMetadata)
            or item.scope != request.scope
            or item.status != "approved"
            for item in approved_sources
        ):
            raise TIAEvidenceD03ReceiptBindingReadError("D03 approved-source snapshot is incomplete or outside the exact Business scope")
        source_by_id = {item.source_id: item for item in approved_sources}
        if len(source_by_id) != len(approved_sources):
            raise TIAEvidenceD03ReceiptBindingReadError("D03 returned duplicate approved-source identities")

        unique_d03 = {item.evidence_id: item for _, item in matched}
        grouped: dict[tuple[str, int], list[D03EvidenceReadBackRequest]] = defaultdict(list)
        for item in unique_d03.values():
            source = source_by_id.get(item.source_id)
            if source is None or source.scope != request.scope or source.status != "approved":
                raise TIAEvidenceD03ReceiptBindingReadError(
                    "D03 evidence has no exact current APPROVED source version"
                )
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
                scope=request.scope,
                context=context,
                destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                correlation_id=correlation_id,
            ))
        receipt_by_id = {item.evidence_id: item for item in receipts}
        if len(receipt_by_id) != len(receipts) or set(receipt_by_id) != set(unique_d03):
            raise TIAEvidenceD03ReceiptBindingReadError("D03 receipts do not exactly cover the selected evidence set")
        if any(
            item.scope != request.scope
            or item.purpose != "model_processing"
            or item.destination_class != UNPAID_EXTERNAL_MODEL_DESTINATION
            for item in receipts
        ):
            raise TIAEvidenceD03ReceiptBindingReadError(
                "D03 byte-read receipts do not preserve the exact scope and authorized processing destination"
            )

        # Re-read the authoritative D03 snapshots after byte verification. This
        # detects project/source/evidence replacement during the read-back window.
        active_after = self._d03.read_active_project(
            context,
            scope=request.scope,
            purpose=self._PURPOSE,
            correlation_id=correlation_id,
            project_id=project.project_id,
        )
        if (
            not isinstance(active_after, ResearchReadPage)
            or active_after.scope != request.scope
            or active_after.outcome is not ResearchReadOutcome.COMPLETE
            or len(active_after.items) != 1
            or active_after.items[0] != project
        ):
            raise TIAEvidenceD03ReceiptBindingReadError("D03 active project changed during receipt verification")
        evidence_after = self._collect_pages(
            lambda cursor: self._d03.list_project_evidence(
                context,
                scope=request.scope,
                purpose=self._PURPOSE,
                correlation_id=correlation_id,
                project_id=project.project_id,
                cursor=cursor,
                page_size=self._PAGE_SIZE,
            ),
            scope=request.scope,
        )
        evidence_after_by_id = {item.evidence_id: item for item in evidence_after}
        if (
            len(evidence_after_by_id) != len(evidence_after)
            or any(evidence_after_by_id.get(evidence_id) != item for evidence_id, item in unique_d03.items())
        ):
            raise TIAEvidenceD03ReceiptBindingReadError("D03 evidence metadata changed during receipt verification")
        approved_after = self._collect_pages(
            lambda cursor: self._d03.list_approved_sources(
                context,
                scope=request.scope,
                purpose=self._PURPOSE,
                correlation_id=correlation_id,
                cursor=cursor,
                page_size=self._PAGE_SIZE,
            ),
            scope=request.scope,
        )
        approved_after_by_id = {item.source_id: item for item in approved_after}
        if len(approved_after_by_id) != len(approved_after) or any(
            approved_after_by_id.get(source_id) != source_by_id[source_id]
            for source_id in {item.source_id for item in unique_d03.values()}
        ):
            raise TIAEvidenceD03ReceiptBindingReadError("D03 approved source version changed during receipt verification")

        bindings = []
        for tia_item, d03_item in matched:
            source = source_by_id[d03_item.source_id]
            receipt = receipt_by_id[d03_item.evidence_id]
            binding_id = _binding_id(
                tia_item, d03_item, project, receipt,
                request.request_id, request.version, link,
            )
            bindings.append(build_tia_evidence_d03_receipt_binding(
                binding_id,
                tia_item,
                d03_item,
                project,
                source,
                receipt,
                request_id=request.request_id,
                request_version=request.version,
                project_link=link,
            ))
        if len({item.binding_id for item in bindings}) != len(bindings):
            raise TIAEvidenceD03ReceiptBindingReadError("D03 receipt binding identities are not unique")
        return tuple(sorted(bindings, key=lambda item: (item.tia_evidence_id, item.binding_id)))

    def _collect_pages(self, read, *, scope: Scope) -> tuple:
        cursor = None
        seen_cursors: set[str] = set()
        expected_fingerprint = None
        expected_snapshot = None
        expected_ordering = None
        items = []
        for _ in range(self._MAX_PAGES):
            page = read(cursor)
            if not isinstance(page, ResearchReadPage) or page.scope != scope:
                raise TIAEvidenceD03ReceiptBindingReadError("D03 page contract or exact Business scope mismatch")
            if page.outcome not in {ResearchReadOutcome.COMPLETE, ResearchReadOutcome.INCOMPLETE}:
                raise TIAEvidenceD03ReceiptBindingReadError("D03 read outcome is not complete")
            if not page.snapshot_ref or not page.ordering or not page.query_fingerprint:
                raise TIAEvidenceD03ReceiptBindingReadError("D03 snapshot identity or deterministic ordering is missing")
            if expected_fingerprint is None:
                expected_fingerprint = page.query_fingerprint
                expected_snapshot = page.snapshot_ref
                expected_ordering = page.ordering
            elif (
                page.query_fingerprint != expected_fingerprint
                or page.snapshot_ref != expected_snapshot
                or page.ordering != expected_ordering
            ):
                raise TIAEvidenceD03ReceiptBindingReadError("D03 pagination identity changed during read")
            if page.outcome is ResearchReadOutcome.COMPLETE:
                if not page.terminal_page or page.next_cursor is not None:
                    raise TIAEvidenceD03ReceiptBindingReadError("D03 terminal-page proof is missing")
                items.extend(page.items)
                return tuple(items)
            if page.terminal_page or not page.next_cursor or page.next_cursor in seen_cursors:
                raise TIAEvidenceD03ReceiptBindingReadError("D03 continuation cursor is invalid")
            items.extend(page.items)
            seen_cursors.add(page.next_cursor)
            cursor = page.next_cursor
        raise TIAEvidenceD03ReceiptBindingReadError("D03 maximum page count exceeded")
