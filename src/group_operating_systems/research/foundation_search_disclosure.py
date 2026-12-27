"""Bridge Foundation's evidence-backed Owner workflow into Group search policy."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Protocol

from group_foundation.models import ApprovalRequestStatus, AuthorityRuleStatus, EvidenceStatus, PermissionStatus
from group_foundation.search_disclosure_approval import (
    SEARCH_DISCLOSURE_APPROVAL_ACTION, SearchDisclosureApprovalCase,
    search_disclosure_approval_request_id, search_disclosure_case_bytes,
)

from .search_disclosure import (
    SEARCH_DISCLOSURE_PURPOSE, SearchDisclosureDisposition,
    SearchRequestDisclosureAuthorization,
)


class SearchDisclosureApprovalRequestLookup(Protocol):
    """Trusted project/task index that maps one exact payload identity to its approval."""

    def find_approval_request_id(self, **identity) -> str | None: ...


class DeterministicSearchDisclosureApprovalRequestLookup:
    """Derive the Foundation request ID from the exact payload identity; no mutable index."""

    def find_approval_request_id(self, **identity) -> str:
        return search_disclosure_approval_request_id(**identity)


class FoundationSearchDisclosureAuthorizationAdapter:
    """Read and revalidate an exact Foundation approval plus its live evidence bytes.

    The lookup only locates an approval request. It cannot authorize disclosure:
    the full Foundation workflow, active Owner authority, evidence readback,
    exact payload binding and expiry are independently rechecked below.
    """

    def __init__(
        self, *, repository, owner_id: str, evidence_content_reader,
        approval_request_lookup: SearchDisclosureApprovalRequestLookup,
        clock=None,
    ) -> None:
        if repository is None or not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("Foundation repository and Owner identity are required")
        if not callable(evidence_content_reader):
            raise TypeError("live Foundation evidence content reader is required")
        if not callable(getattr(approval_request_lookup, "find_approval_request_id", None)):
            raise TypeError("trusted approval-request lookup is required")
        self._repository = repository
        self._owner_id = owner_id
        self._read_evidence = evidence_content_reader
        self._lookup = approval_request_lookup
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def find_current_authorization(
        self, *, business_id: str, actor_id: str, task_id: str,
        request_id: str, request_version: int, plan_digest: str,
        payload_sha256: str, provider_id: str, provider_version: str,
        service_id: str, purpose: str,
    ) -> SearchRequestDisclosureAuthorization | None:
        identity = dict(
            business_id=business_id, actor_id=actor_id, task_id=task_id,
            request_id=request_id, request_version=request_version,
            plan_digest=plan_digest, payload_sha256=payload_sha256,
            provider_id=provider_id, provider_version=provider_version,
            service_id=service_id, purpose=purpose,
        )
        approval_request_id = self._lookup.find_approval_request_id(**identity)
        if not isinstance(approval_request_id, str) or not approval_request_id.strip():
            return None
        try:
            snapshot = self._snapshot(approval_request_id, business_id)
            request = snapshot.request
            if request is None or ApprovalRequestStatus(request.status) != ApprovalRequestStatus.APPROVED:
                return None
            evidence, case, content = self._case_evidence(request)
            if not self._case_matches(case, identity, approval_request_id):
                return None
            active_rules = [
                item for item in snapshot.authority_rules
                if AuthorityRuleStatus(item.status) == AuthorityRuleStatus.ACTIVE
            ]
            if len(active_rules) != 1 or request.reviewer_id is None:
                return None
            rule = active_rules[0]
            business = self._repository.get_business(case.business_id)
            if business is None or (
                business.group_id != case.group_id or business.company_id != case.company_id
                or request.requester_id != case.actor_id
            ):
                return None
            return SearchRequestDisclosureAuthorization(
                authorization_id=case.authorization_id,
                authorization_version=1,
                business_id=case.business_id,
                actor_id=case.actor_id,
                task_id=case.task_id,
                request_id=case.request_id,
                request_version=case.request_version,
                plan_digest=case.plan_digest,
                payload_sha256=case.payload_sha256,
                provider_id=case.provider_id,
                provider_version=case.provider_version,
                service_id=case.service_id,
                purpose=case.purpose,
                disposition=SearchDisclosureDisposition.ALLOW,
                effective_classification=case.effective_classification,
                approved_query_ids=case.approved_query_ids,
                source_lineage_refs=case.source_lineage_refs,
                reviewer_id=request.reviewer_id,
                reviewer_authority_ref=rule.rule_id,
                approval_ref=approval_request_id,
                reviewed_at=request.updated_at,
                expires_at=case.expires_at,
                record_digest=sha256(content).hexdigest(),
                authority_evidence_ref=evidence.evidence_ref,
            )
        except Exception:
            return None

    def verify_authorization(self, authorization: SearchRequestDisclosureAuthorization) -> bool:
        try:
            now = self._clock()
            if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
                return False
            now = now.astimezone(timezone.utc)
            expiry = datetime.fromisoformat(authorization.expires_at.replace("Z", "+00:00"))
            reviewed = datetime.fromisoformat(authorization.reviewed_at.replace("Z", "+00:00"))
            if not (reviewed <= now < expiry):
                return False
            snapshot = self._snapshot(
                authorization.approval_ref, authorization.business_id,
            )
            request = snapshot.request
            approval = snapshot.approval
            if request is None or approval is None:
                return False
            if ApprovalRequestStatus(request.status) != ApprovalRequestStatus.APPROVED:
                return False
            if (
                request.action != SEARCH_DISCLOSURE_APPROVAL_ACTION
                or request.scope_key != f"business:{authorization.business_id}"
                or request.approver_id != self._owner_id
                or request.reviewer_id != authorization.reviewer_id
                or request.reviewer_outcome != "approved"
                or not request.reviewer_id
                or request.reviewer_id in {request.requester_id, request.preparer_id, self._owner_id}
                or request.preparer_id == self._owner_id
                or request.updated_at != authorization.reviewed_at
            ):
                return False
            if (
                approval.action != request.action or approval.scope_key != request.scope_key
                or approval.approver_id != self._owner_id or approval.approved is not True
                or approval.preparer_id != request.preparer_id
                or approval.reviewer_id != request.reviewer_id
            ):
                return False
            permission = snapshot.permission
            if permission is None or PermissionStatus(permission.status) != PermissionStatus.ACTIVE or not permission.owner_reserved:
                return False
            active_rules = [
                item for item in snapshot.authority_rules
                if AuthorityRuleStatus(item.status) == AuthorityRuleStatus.ACTIVE
            ]
            if len(active_rules) != 1:
                return False
            rule = active_rules[0]
            if (
                rule.rule_id != authorization.reviewer_authority_ref
                or rule.approver_type != "OWNER_ONLY"
                or not rule.independent_review_required
            ):
                return False
            if request.preparer_id in snapshot.owner_employee_ids or request.reviewer_id in snapshot.owner_employee_ids:
                return False
            evidence, case, content = self._case_evidence(request)
            if evidence.evidence_ref != authorization.authority_evidence_ref:
                return False
            if sha256(content).hexdigest() != authorization.record_digest:
                return False
            business = self._repository.get_business(authorization.business_id)
            if business is None or (
                business.group_id != case.group_id
                or business.company_id != case.company_id
                or request.requester_id != authorization.actor_id
            ):
                return False
            if not self._case_matches(case, dict(
                business_id=authorization.business_id, actor_id=authorization.actor_id,
                task_id=authorization.task_id, request_id=authorization.request_id,
                request_version=authorization.request_version, plan_digest=authorization.plan_digest,
                payload_sha256=authorization.payload_sha256, provider_id=authorization.provider_id,
                provider_version=authorization.provider_version, service_id=authorization.service_id,
                purpose=authorization.purpose,
            ), authorization.approval_ref):
                return False
            return (
                case.authorization_id == authorization.authorization_id
                and case.approved_query_ids == authorization.approved_query_ids
                and case.source_lineage_refs == authorization.source_lineage_refs
                and case.effective_classification == authorization.effective_classification
                and case.expires_at == authorization.expires_at
            )
        except Exception:
            return False

    def _snapshot(self, approval_request_id: str, business_id: str):
        snapshot = self._repository.get_approval_verification_snapshot(
            approval_request_id,
            action=SEARCH_DISCLOSURE_APPROVAL_ACTION,
            scope_key=f"business:{business_id}",
            owner_id=self._owner_id,
        )
        if snapshot.request is None:
            raise ValueError("Foundation search disclosure approval is absent")
        business = self._repository.get_business(business_id)
        if business is None:
            raise ValueError("Foundation Business scope is absent")
        return snapshot

    def _case_evidence(self, request):
        if not request.evidence_refs:
            raise ValueError("Foundation approval has no search disclosure evidence")
        matches = [
            self._repository.get_evidence_record_by_ref(ref)
            for ref in request.evidence_refs if ref.startswith("evidence://")
        ]
        matches = [item for item in matches if item is not None and item.filename == "search-disclosure-approval.json"]
        if len(matches) != 1:
            raise ValueError("Foundation approval must have exactly one search disclosure case evidence")
        evidence = matches[0]
        if (
            evidence.resource_type != "approval_request"
            or evidence.resource_id != request.request_id
            or evidence.uploaded_by != request.requester_id
            or EvidenceStatus(evidence.status) != EvidenceStatus.INTEGRITY_VERIFIED
        ):
            raise ValueError("Foundation search disclosure evidence binding is invalid")
        content = self._read_evidence(evidence.evidence_id)
        if (
            not isinstance(content, bytes) or len(content) != evidence.size_bytes
            or sha256(content).hexdigest() != evidence.sha256
        ):
            raise ValueError("Foundation search disclosure evidence readback failed")
        payload = json.loads(content.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Foundation search disclosure evidence must contain one JSON object")
        payload["approved_query_ids"] = tuple(payload.get("approved_query_ids", ()))
        payload["source_lineage_refs"] = tuple(payload.get("source_lineage_refs", ()))
        payload["approved_query_payloads"] = tuple(payload.get("approved_query_payloads", ()))
        case = SearchDisclosureApprovalCase(**payload)
        if search_disclosure_case_bytes(case) != content:
            raise ValueError("Foundation search disclosure evidence is not canonically encoded")
        if case.approval_request_id != request.request_id:
            raise ValueError("Foundation search disclosure case request binding mismatch")
        return evidence, case, content

    @staticmethod
    def _case_matches(case: SearchDisclosureApprovalCase, identity: dict, approval_request_id: str) -> bool:
        expected = {
            "approval_request_id": approval_request_id,
            "business_id": identity["business_id"],
            "actor_id": identity["actor_id"],
            "task_id": identity["task_id"],
            "request_id": identity["request_id"],
            "request_version": identity["request_version"],
            "plan_digest": identity["plan_digest"],
            "payload_sha256": identity["payload_sha256"],
            "provider_id": identity["provider_id"],
            "provider_version": identity["provider_version"],
            "service_id": identity["service_id"],
            "purpose": identity["purpose"],
        }
        return all(getattr(case, key) == value for key, value in expected.items())
