"""Bridge paid provider usage to approved Foundation Owner requests."""

from __future__ import annotations

from .models import ApprovalRequestStatus, AuthorityRuleStatus, PermissionStatus
from .permission_ids import is_valid_permission_id, is_valid_permission_segment
from .repository import RegistryRepository


def provider_usage_approval_action(provider_id: str, service_id: str) -> str:
    """Return the exact action string required for a provider/service approval."""
    for name, value in (("provider_id", provider_id), ("service_id", service_id)):
        if (
            not isinstance(value, str)
            or not value.strip()
            or not is_valid_permission_segment(value)
            or len(value.encode("utf-8")) > 128
        ):
            raise ValueError(f"{name} must be one valid ASCII permission segment")
    action = f"provider_usage:{provider_id}:{service_id}"
    if not is_valid_permission_id(action):
        raise ValueError("provider/service permission identifier exceeds the accepted bound")
    return action


class FoundationProviderUsageApprovalVerifier:
    """Verify each paid reservation against a completed, independent Owner approval.

    The approval reference is the Foundation approval-request ID. The verifier
    reads the repository's current approval-request record on every reservation,
    so an absent, pending, rejected, withdrawn, mismatched, or unreviewed request
    cannot authorize paid usage.
    """

    def __init__(self, repository: RegistryRepository, *, owner_id: str) -> None:
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        self._repository = repository
        self._owner_id = owner_id

    def __call__(self, policy) -> bool:
        reference = policy.approval_reference
        if not isinstance(reference, str) or not reference.strip():
            return False
        action = provider_usage_approval_action(policy.provider_id, policy.service_id)
        scope_key = f"business:{policy.business_id}"
        snapshot = self._repository.get_approval_verification_snapshot(
            reference, action=action, scope_key=scope_key, owner_id=self._owner_id,
        )
        request = snapshot.request
        approval = snapshot.approval
        permission = snapshot.permission
        authority_rule = next((
            rule for rule in snapshot.authority_rules
            if AuthorityRuleStatus(rule.status) == AuthorityRuleStatus.ACTIVE
        ), None)
        owner_employee_ids = snapshot.owner_employee_ids
        if request is None or approval is None:
            return False
        return (
            ApprovalRequestStatus(request.status) == ApprovalRequestStatus.APPROVED
            and request.approver_id == self._owner_id
            and request.scope_key == scope_key
            and request.action == action
            and request.reviewer_outcome == "approved"
            and bool(request.reviewer_id)
            and request.reviewer_id != self._owner_id
            and request.preparer_id != self._owner_id
            and request.preparer_id != request.reviewer_id
            and request.preparer_id not in owner_employee_ids
            and request.reviewer_id not in owner_employee_ids
            and approval.action == request.action
            and approval.scope_key == request.scope_key
            and approval.approver_id == self._owner_id
            and approval.approved is True
            and approval.preparer_id == request.preparer_id
            and approval.reviewer_id == request.reviewer_id
            and permission is not None
            and PermissionStatus(permission.status) == PermissionStatus.ACTIVE
            and permission.owner_reserved is True
            and authority_rule is not None
            and AuthorityRuleStatus(authority_rule.status) == AuthorityRuleStatus.ACTIVE
            and authority_rule.approver_type == "OWNER_ONLY"
            and authority_rule.independent_review_required is True
        )
