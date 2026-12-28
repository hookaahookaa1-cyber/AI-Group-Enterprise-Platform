"""Foundation workflow for exact, Owner-approved outbound research disclosure.

The case payload is immutable evidence attached to the ordinary Foundation
approval request. This module creates no authority by itself: the active
Owner-only rule, final authenticated Owner decision and live evidence
readback are required by the verifier adapter. No independent reviewer is required
under DEC-AUTH-005.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from uuid import uuid4

from .errors import AccessDeniedError, InvalidRecordError
from .models import ApprovalRequestStatus
from .repository import AuditEvent

SEARCH_DISCLOSURE_APPROVAL_ACTION = "research.search.disclosure"
SEARCH_DISCLOSURE_PURPOSE = "tia.research.search"
SEARCH_DISCLOSURE_APPROVAL_REQUEST_PREFIX = "APR-SEARCH-DISCLOSURE-"


def search_disclosure_approval_request_id(
    *, business_id: str, actor_id: str, task_id: str, request_id: str,
    request_version: int, plan_digest: str, payload_sha256: str,
    provider_id: str, provider_version: str, service_id: str,
    purpose: str = SEARCH_DISCLOSURE_PURPOSE,
) -> str:
    """Derive one stable locator from payload identity; task IDs cannot rotate its identity."""
    identity = {
        "business_id": business_id, "actor_id": actor_id,
        "request_id": request_id, "request_version": request_version,
        "plan_digest": plan_digest, "payload_sha256": payload_sha256,
        "provider_id": provider_id, "provider_version": provider_version,
        "service_id": service_id, "purpose": purpose,
    }
    if not isinstance(task_id, str) or not task_id.strip():
        raise ValueError("task_id is required for deterministic disclosure request identity")
    for key, value in identity.items():
        if isinstance(value, bool) or value is None or not str(value).strip():
            raise ValueError(f"{key} is required for deterministic disclosure request identity")
    canonical = json.dumps(
        identity, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    return SEARCH_DISCLOSURE_APPROVAL_REQUEST_PREFIX + sha256(canonical).hexdigest()


@dataclass(frozen=True, slots=True)
class SearchDisclosureApprovalCase:
    authorization_id: str
    approval_request_id: str
    group_id: str
    company_id: str
    business_id: str
    actor_id: str
    task_id: str
    request_id: str
    request_version: int
    plan_digest: str
    payload_sha256: str
    provider_id: str
    provider_version: str
    service_id: str
    purpose: str
    effective_classification: str
    approved_query_ids: tuple[str, ...]
    source_lineage_refs: tuple[str, ...]
    created_at: str
    expires_at: str
    idempotency_key_sha256: str | None = None
    approved_query_payloads: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field in (
            "authorization_id", "approval_request_id", "group_id", "company_id",
            "business_id", "actor_id", "task_id", "request_id", "plan_digest",
            "payload_sha256", "provider_id", "provider_version", "service_id",
            "purpose", "effective_classification", "created_at", "expires_at",
        ):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
        for field in ("request_version",):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{field} must be a positive integer")
        payload_digest = self.payload_sha256.removeprefix("sha256:")
        if len(payload_digest) != 64:
            raise ValueError("payload_sha256 must be a SHA-256 digest")
        if any(c not in "0123456789abcdef" for c in payload_digest):
            raise ValueError("payload_sha256 must be a lowercase SHA-256 digest")
        object.__setattr__(self, "payload_sha256", payload_digest)
        if self.purpose != SEARCH_DISCLOSURE_PURPOSE:
            raise ValueError("unsupported search disclosure purpose")
        if self.effective_classification != "public":
            raise ValueError("only an explicitly reviewed public projection can be approved")
        for field in ("approved_query_ids", "source_lineage_refs"):
            values = getattr(self, field)
            if not isinstance(values, tuple) or not values or len(values) != len(set(values)):
                raise ValueError(f"{field} must be a non-empty unique immutable tuple")
            if any(not isinstance(value, str) or not value.strip() for value in values):
                raise ValueError(f"{field} entries must be non-empty")
        if len(self.approved_query_ids) > 100 or len(self.source_lineage_refs) > 256:
            raise ValueError("search disclosure approval exceeds bounded query/lineage limits")
        created = _utc(self.created_at, "created_at")
        expires = _utc(self.expires_at, "expires_at")
        if expires <= created:
            raise ValueError("search disclosure approval expiry must follow creation")
        if self.idempotency_key_sha256 is not None and (
            len(self.idempotency_key_sha256) != 64
            or any(c not in "0123456789abcdef" for c in self.idempotency_key_sha256)
        ):
            raise ValueError("idempotency_key_sha256 must be a lowercase SHA-256 digest")
        if not isinstance(self.approved_query_payloads, tuple) or len(self.approved_query_payloads) > 100:
            raise ValueError("approved_query_payloads must be an immutable tuple of at most 100 entries")
        if any(not isinstance(value, str) or not value.strip() for value in self.approved_query_payloads):
            raise ValueError("approved query payloads must be non-empty canonical JSON strings")
        if self.approved_query_payloads and len(self.approved_query_payloads) != len(self.approved_query_ids):
            raise ValueError("approved query payloads must align one-to-one with approved query IDs")


def _utc(value: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp")
    return parsed.astimezone(timezone.utc)


def search_disclosure_case_bytes(case: SearchDisclosureApprovalCase) -> bytes:
    if not isinstance(case, SearchDisclosureApprovalCase):
        raise TypeError("SearchDisclosureApprovalCase is required")
    return json.dumps(
        asdict(case), ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")


def search_disclosure_case_sha256(case: SearchDisclosureApprovalCase) -> str:
    return sha256(search_disclosure_case_bytes(case)).hexdigest()


class FoundationSearchDisclosureApprovalWorkflow:
    """Create a draft, evidence-bound Foundation approval request and submit it."""

    def __init__(self, foundation_application, *, require_durable_store: bool = True) -> None:
        if foundation_application is None:
            raise ValueError("FoundationApplication is required")
        evidence = getattr(foundation_application, "evidence", None)
        if evidence is None:
            raise ValueError("Foundation evidence storage is required")
        capabilities = getattr(evidence.content_store, "capabilities", None)
        if require_durable_store and not getattr(capabilities, "durable", False):
            raise ValueError("search disclosure approvals require durable Foundation evidence storage")
        self._foundation = foundation_application

    def create_and_submit(
        self, case: SearchDisclosureApprovalCase, *, requester_id: str,
        preparer_id: str,
    ):
        if not isinstance(case, SearchDisclosureApprovalCase):
            raise TypeError("SearchDisclosureApprovalCase is required")
        if case.approval_request_id.strip() == "":
            raise InvalidRecordError("approval request ID is required")
        business = self._foundation.repository.get_business(case.business_id)
        if business is None or (
            business.group_id != case.group_id or business.company_id != case.company_id
        ):
            raise InvalidRecordError("search disclosure case is outside the declared Business scope")
        if case.actor_id != requester_id:
            raise InvalidRecordError("search disclosure actor must be the registered requester")
        if case.purpose != SEARCH_DISCLOSURE_PURPOSE:
            raise InvalidRecordError("search disclosure purpose mismatch")
        expected_request_id = search_disclosure_approval_request_id(
            business_id=case.business_id, actor_id=case.actor_id,
            task_id=case.task_id, request_id=case.request_id,
            request_version=case.request_version, plan_digest=case.plan_digest,
            payload_sha256=case.payload_sha256, provider_id=case.provider_id,
            provider_version=case.provider_version, service_id=case.service_id,
            purpose=case.purpose,
        )
        if case.approval_request_id != expected_request_id:
            raise InvalidRecordError("Foundation approval request ID is not bound to the exact disclosure payload")

        existing = self._foundation.repository.get_approval_request(case.approval_request_id)
        if existing is not None:
            if not existing.evidence_refs:
                raise InvalidRecordError("existing search disclosure approval has different payload evidence")
            records = [
                self._foundation.repository.get_evidence_record_by_ref(ref)
                for ref in existing.evidence_refs if ref.startswith("evidence://")
            ]
            records = [
                item for item in records
                if item is not None and item.filename == "search-disclosure-approval.json"
            ]
            if len(records) != 1:
                raise InvalidRecordError("existing search disclosure approval has different payload evidence")
            evidence = records[0]
            existing_content = self._foundation.evidence.read_verified_content(evidence.evidence_id)
            if existing_content != search_disclosure_case_bytes(case):
                raise InvalidRecordError("search disclosure approval locator is already bound to a different payload")
            return existing, evidence

        workflow = self._foundation.access
        request = workflow.create_approval_request(
            request_id=case.approval_request_id,
            action=SEARCH_DISCLOSURE_APPROVAL_ACTION,
            business_id=case.business_id,
            requester_id=requester_id,
            preparer_id=preparer_id,
        )
        evidence_id = f"SEARCH-DISCLOSURE-{uuid4().hex}"
        evidence = self._foundation.evidence.register(
            evidence_id=evidence_id,
            resource_type="approval_request",
            resource_id=request.request_id,
            filename="search-disclosure-approval.json",
            declared_media_type="application/json",
            content=search_disclosure_case_bytes(case),
            uploaded_by=requester_id,
        )
        verified = self._foundation.evidence.verify_integrity(
            evidence.evidence_id, actor_id=requester_id,
        )
        if verified.status.value != "integrity_verified":
            raise InvalidRecordError("search disclosure case evidence failed integrity verification")
        workflow.attach_evidence_to_approval_request(
            request.request_id, evidence_ref=evidence.evidence_ref, actor_id=requester_id,
        )
        submitted = workflow.submit_approval_request(
            request.request_id, actor_id=requester_id,
        )
        return submitted, evidence


    def revoke(self, approval_request_id: str, *, actor_id: str, reason: str):
        """Owner-revoke one approved disclosure; every later lookup observes REJECTED."""
        workflow = self._foundation.access
        if actor_id != workflow.owner_id:
            raise AccessDeniedError("only the configured Owner may revoke a search disclosure approval")
        if not isinstance(reason, str) or not reason.strip():
            raise InvalidRecordError("search disclosure revocation requires a reason")
        request = self._foundation.repository.get_approval_request(approval_request_id)
        if request is None or request.action != SEARCH_DISCLOSURE_APPROVAL_ACTION:
            raise InvalidRecordError("the exact search disclosure approval request does not exist")
        if ApprovalRequestStatus(request.status) != ApprovalRequestStatus.APPROVED:
            raise InvalidRecordError("only an approved search disclosure may be revoked")
        from dataclasses import replace
        updated = replace(
            request, status=ApprovalRequestStatus.REJECTED,
            decision_reason=reason.strip(),
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
        with self._foundation.repository.transaction():
            self._foundation.repository.update_approval_request(updated)
            self._foundation.repository.append_audit(AuditEvent(
                event_id=f"audit:search-disclosure:revoke:{approval_request_id}",
                actor_id=actor_id, action="search_disclosure_approval.revoke",
                resource_type="approval_request", resource_id=approval_request_id,
                scope_key=request.scope_key, outcome="revoked", reason=reason.strip(),
            ))
        return updated
