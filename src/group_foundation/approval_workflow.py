"""Deny-by-default authorization, permission and approval controls."""

from __future__ import annotations

from uuid import uuid4
from datetime import datetime, timezone
from typing import Callable

from .errors import AccessDeniedError, DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import (Assignment, AssignmentStatus, Business, Company, Department, Employee, Group, JobRole, LegalEntity, PrincipalIdentity, IdentityStatus, ReportingRelationship, RolePermissionGrant, PermissionDefinition, PermissionStatus, ApprovalAuthorityRule, AuthorityRuleStatus, ApprovalRequestStatus, EvidenceStatus, Scope)
from .repository import ApprovalRecord, ApprovalRequest, AuditEvent, PermissionGrant, RegistryRepository
from .workforce_identity import IdentityLifecycleService
from .usage_overrun_approval import (ProviderUsageOverrunApproval, UsageOverrunApprovalState, USAGE_OVERRUN_APPROVAL_ACTION)
from .registry_service import RegistryService

OWNER_RESERVED_ACTIONS = frozenset({
    "finance.commit", "legal.execute", "contract.bind",
    "subscription.activate", "strategy.restructure", "production.launch", "company.registry.create",
    "company.factory.post_preflight_decide",
})


class ApprovalWorkflowMixin:
    def _owner_employee_ids(self) -> set[str]:
        """Resolve workforce employees linked to the reserved Owner principal."""
        return {
            identity.employee_id
            for identity in self.repository.identities.values()
            if identity.identity_id == self.owner_id
        }

    def _active_authority_rule(self, action: str, scope_key: str) -> ApprovalAuthorityRule:
        rule = next((
            item for item in self.repository.authority_rules.values()
            if item.action == action and item.scope_key == scope_key
            and AuthorityRuleStatus(item.status) == AuthorityRuleStatus.ACTIVE
        ), None)
        if rule is None or rule.approver_type != "OWNER_ONLY":
            raise AccessDeniedError("No supported active authority rule covers this request")
        definition = self.repository.permission_catalog.get(action)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE or not definition.owner_reserved:
            raise InvalidRecordError("Approval request requires an active Owner-reserved permission")
        return rule

    def _approval_request(self, request_id: str) -> ApprovalRequest:
        request = self.repository.approval_requests.get(request_id)
        if request is None:
            raise RecordNotFoundError(f"Approval request not found: {request_id}")
        return request

    def _provider_usage_overrun_artifact_for_request(
        self, request_id: str,
    ) -> ProviderUsageOverrunApproval | None:
        matches = [
            item for item in self.repository.provider_usage_overrun_approvals.values()
            if item.approval_request_id == request_id
        ]
        if len(matches) > 1:
            raise InvalidRecordError("An approval request cannot bind multiple usage-overrun artifacts")
        return matches[0] if matches else None

    def create_provider_usage_overrun_approval_request(
        self, *, request_id: str, artifact: ProviderUsageOverrunApproval,
        requester_id: str, preparer_id: str,
    ) -> tuple[ApprovalRequest, ProviderUsageOverrunApproval]:
        """Create a Draft Owner workflow request and its immutable case artifact atomically."""
        if artifact.approval_request_id != request_id:
            raise InvalidRecordError("Artifact must bind the exact Foundation approval request ID")
        if artifact.state != UsageOverrunApprovalState.PENDING:
            raise InvalidRecordError("New usage-overrun artifact must be Pending")
        from dataclasses import replace
        generated = replace(
            artifact, artifact_id=f"foundation-usage-overrun:{uuid4()}",
        )
        with self.repository.transaction():
            request = self.create_approval_request(
                request_id=request_id, action=USAGE_OVERRUN_APPROVAL_ACTION,
                business_id=generated.business_id, requester_id=requester_id,
                preparer_id=preparer_id,
            )
            self.repository.add_provider_usage_overrun_approval(generated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:usage-overrun-artifact:create:{generated.artifact_id}",
                actor_id=requester_id, action="provider_usage_overrun_artifact.create",
                resource_type="provider_usage_overrun_approval",
                resource_id=generated.artifact_id, scope_key=request.scope_key,
                outcome="pending",
            ))
        return request, generated

    @staticmethod
    def _approval_scope_key(scope: Scope) -> str:
        if not isinstance(scope, Scope) or not isinstance(scope.group_id, str) or not scope.group_id.strip():
            raise InvalidRecordError("A valid Group/Company/Business scope is required")
        if scope.business_id is not None:
            if not scope.company_id:
                raise InvalidRecordError("Business approval scope must include its Company")
            return f"business:{scope.business_id}"
        if scope.company_id is not None:
            return f"company:{scope.company_id}"
        return f"group:{scope.group_id}"

    def _validate_approval_scope(self, scope: Scope) -> str:
        scope_key = self._approval_scope_key(scope)
        group = self.repository.groups.get(scope.group_id)
        if group is None:
            raise RecordNotFoundError("Approval request Group scope does not exist")
        if scope.company_id is not None:
            company = self.repository.companies.get(scope.company_id)
            if company is None:
                raise RecordNotFoundError("Approval request Company scope does not exist")
            if company.group_id != scope.group_id:
                raise InvalidRecordError("Approval request Company is outside the supplied Group")
        if scope.business_id is not None:
            business = self.repository.businesses.get(scope.business_id)
            if business is None:
                raise RecordNotFoundError("Approval request Business scope does not exist")
            if (
                business.group_id != scope.group_id
                or business.company_id != scope.company_id
            ):
                raise InvalidRecordError("Approval request Business is outside the supplied Group/Company")
        return scope_key

    def create_scoped_approval_request(
        self, *, request_id: str, action: str, scope: Scope,
        requester_id: str, preparer_id: str, evidence_refs: tuple[str, ...] = (),
    ) -> ApprovalRequest:
        if requester_id not in self.repository.employees or preparer_id not in self.repository.employees:
            raise AccessDeniedError("Requester and preparer must be registered workforce principals")
        if not isinstance(request_id, str) or not request_id.strip():
            raise InvalidRecordError("A request ID is required")
        if not isinstance(action, str) or not action.strip():
            raise InvalidRecordError("An approval action is required")
        refs = tuple(str(reference).strip() for reference in evidence_refs)
        if any(not reference for reference in refs):
            raise InvalidRecordError("Evidence references must be non-empty")
        scope_key = self._validate_approval_scope(scope)
        self._active_authority_rule(action, scope_key)
        now = datetime.now(timezone.utc).isoformat()
        request = ApprovalRequest(
            request_id, action, scope_key, requester_id, preparer_id,
            ApprovalRequestStatus.DRAFT, evidence_refs=refs,
            created_at=now, updated_at=now,
        )
        with self.repository.transaction():
            self.repository.add_approval_request(request)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:create:{request_id}",
                actor_id=requester_id, action="approval_request.create",
                resource_type="approval_request", resource_id=request_id,
                scope_key=scope_key, outcome="draft",
            ))
        return request

    def create_approval_request(
        self, *, request_id: str, action: str, business_id: str,
        requester_id: str, preparer_id: str, evidence_refs: tuple[str, ...] = (),
    ) -> ApprovalRequest:
        business = self.repository.businesses.get(business_id)
        if business is None:
            raise RecordNotFoundError("Approval request business scope does not exist")
        return self.create_scoped_approval_request(
            request_id=request_id, action=action,
            scope=Scope(business.group_id, company_id=business.company_id, business_id=business_id),
            requester_id=requester_id, preparer_id=preparer_id,
            evidence_refs=evidence_refs,
        )

    def _validate_registered_evidence_refs(self, request: ApprovalRequest) -> None:
        for reference in request.evidence_refs:
            if not reference.startswith("evidence://"):
                # Legacy external references remain opaque and are not promoted
                # to registered or integrity-verified evidence.
                continue
            evidence = next(
                (item for item in self.repository.evidence_records.values()
                 if item.evidence_ref == reference), None
            )
            if evidence is None:
                raise RecordNotFoundError("Registered evidence reference does not exist")
            # Check binding and ownership before reading content. This avoids
            # triggering storage I/O for evidence the request is not entitled to use.
            if evidence.resource_type != "approval_request" or evidence.resource_id != request.request_id:
                raise AccessDeniedError("Evidence is not bound to this approval request")
            if evidence.uploaded_by != request.requester_id:
                raise AccessDeniedError("Registered approval evidence must be uploaded by the requester")
            if EvidenceStatus(evidence.status) != EvidenceStatus.INTEGRITY_VERIFIED:
                raise AccessDeniedError("Registered evidence must pass integrity verification before workflow progression")
            if self.evidence_integrity_verifier is None:
                raise AccessDeniedError("Live evidence integrity verification is unavailable")
            # Re-read the bytes and compare their digest at every workflow gate;
            # a previously verified status is not sufficient if content changed later.
            if not self.evidence_integrity_verifier(evidence.evidence_id):
                raise AccessDeniedError("Evidence content no longer matches its registered integrity digest")

    def attach_evidence_to_approval_request(
        self, request_id: str, *, evidence_ref: str, actor_id: str,
    ) -> ApprovalRequest:
        request = self._approval_request(request_id)
        if actor_id != request.requester_id:
            raise AccessDeniedError("Only the registered requester may attach approval evidence")
        if ApprovalRequestStatus(request.status) != ApprovalRequestStatus.DRAFT:
            raise InvalidRecordError("Evidence can only be attached while the request is Draft")
        evidence = next(
            (item for item in self.repository.evidence_records.values()
             if item.evidence_ref == evidence_ref), None
        )
        if evidence is None:
            raise RecordNotFoundError("Registered evidence reference does not exist")
        if evidence.resource_type != "approval_request" or evidence.resource_id != request_id:
            raise AccessDeniedError("Evidence is not registered against this approval request")
        if evidence.uploaded_by != actor_id:
            raise AccessDeniedError("Only the evidence uploader may attach it to the request")
        if EvidenceStatus(evidence.status) != EvidenceStatus.INTEGRITY_VERIFIED:
            raise AccessDeniedError("Evidence must pass integrity verification before attachment")
        if self.evidence_integrity_verifier is None or not self.evidence_integrity_verifier(evidence.evidence_id):
            raise AccessDeniedError("Evidence content must pass a live integrity check before attachment")
        if evidence_ref in request.evidence_refs:
            return request
        from dataclasses import replace
        updated = replace(
            request, evidence_refs=request.evidence_refs + (evidence_ref,),
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
        with self.repository.transaction():
            self.repository.update_approval_request(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:evidence:{request_id}:{evidence.evidence_id}",
                actor_id=actor_id, action="approval_request.evidence.attach",
                resource_type="approval_request", resource_id=request_id,
                scope_key=request.scope_key, outcome="attached",
            ))
        return updated

    def submit_approval_request(self, request_id: str, *, actor_id: str) -> ApprovalRequest:
        request = self._approval_request(request_id)
        if actor_id != request.requester_id:
            raise AccessDeniedError("Only the registered requester may submit this request")
        if ApprovalRequestStatus(request.status) != ApprovalRequestStatus.DRAFT:
            raise InvalidRecordError("Only Draft approval requests may be submitted")
        self._active_authority_rule(request.action, request.scope_key)
        if request.action == USAGE_OVERRUN_APPROVAL_ACTION:
            artifact = self._provider_usage_overrun_artifact_for_request(request_id)
            if artifact is None or artifact.state != UsageOverrunApprovalState.PENDING:
                raise AccessDeniedError("A Pending exact-case usage-overrun artifact is required before submission")
        self._validate_registered_evidence_refs(request)
        from dataclasses import replace
        updated = replace(request, status=ApprovalRequestStatus.SUBMITTED,
                          updated_at=datetime.now(timezone.utc).isoformat())
        with self.repository.transaction():
            self.repository.update_approval_request(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:submit:{request_id}",
                actor_id=actor_id, action="approval_request.submit",
                resource_type="approval_request", resource_id=request_id,
                scope_key=request.scope_key, outcome="submitted",
            ))
        return updated

    def review_approval_request(
        self, request_id: str, *, reviewer_id: str, approved: bool, reason: str = "",
    ) -> ApprovalRequest:
        request = self._approval_request(request_id)
        owner_employee_ids = self._owner_employee_ids()
        if (
            reviewer_id not in self.repository.employees
            or reviewer_id in {request.requester_id, request.preparer_id, self.owner_id}
            or reviewer_id in owner_employee_ids
        ):
            raise AccessDeniedError(
                "Reviewer must be a registered principal independent of requester, preparer and Owner"
            )
        if ApprovalRequestStatus(request.status) != ApprovalRequestStatus.SUBMITTED:
            raise InvalidRecordError("Only Submitted requests may be reviewed")
        rule = self._active_authority_rule(request.action, request.scope_key)
        self._validate_registered_evidence_refs(request)
        if not approved and not reason.strip():
            raise InvalidRecordError("A review rejection requires a reason")
        if not approved:
            target = ApprovalRequestStatus.REJECTED
        else:
            target = ApprovalRequestStatus.REVIEWED
        from dataclasses import replace
        updated = replace(request, status=target, reviewer_id=reviewer_id,
                          reviewer_outcome="approved" if approved else "rejected",
                          decision_reason=reason,
                          updated_at=datetime.now(timezone.utc).isoformat())
        with self.repository.transaction():
            self.repository.update_approval_request(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:review:{request_id}",
                actor_id=reviewer_id, action="approval_request.review",
                resource_type="approval_request", resource_id=request_id,
                scope_key=request.scope_key, outcome=target.value, reason=reason,
            ))
        return updated

    def decide_approval_request(
        self, request_id: str, *, approver_id: str, approved: bool, reason: str = "",
    ) -> ApprovalRequest:
        request = self._approval_request(request_id)
        if approver_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may make the final approval decision")
        rule = self._active_authority_rule(request.action, request.scope_key)
        self._validate_registered_evidence_refs(request)
        status = ApprovalRequestStatus(request.status)
        allowed_statuses = {ApprovalRequestStatus.SUBMITTED, ApprovalRequestStatus.REVIEWED}
        if status not in allowed_statuses:
            raise InvalidRecordError("Only Submitted or Reviewed requests can receive a final decision")
        if rule.independent_review_required and status != ApprovalRequestStatus.REVIEWED:
            raise AccessDeniedError("An independent review is required before final Owner decision")
        if not approved and not reason.strip():
            raise InvalidRecordError("A final rejection requires a reason")
        from dataclasses import replace
        target = ApprovalRequestStatus.APPROVED if approved else ApprovalRequestStatus.REJECTED
        updated = replace(request, status=target, approver_id=approver_id,
                          decision_reason=reason,
                          updated_at=datetime.now(timezone.utc).isoformat())
        # The approval record, request transition and audit event form one
        # business operation: none may persist unless all three writes succeed.
        with self.repository.transaction():
            if approved:
                self._record_owner_approval(ApprovalRecord(
                    f"approval:{request_id}", request.action, request.scope_key,
                    approver_id, True, request.preparer_id, request.reviewer_id,
                ))
            self.repository.update_approval_request(updated)
            if approved and request.action == USAGE_OVERRUN_APPROVAL_ACTION:
                artifact = self._provider_usage_overrun_artifact_for_request(request_id)
                if artifact is None or artifact.state != UsageOverrunApprovalState.PENDING:
                    raise AccessDeniedError("Owner approval requires one Pending exact-case usage-overrun artifact")
                from dataclasses import replace
                activated = replace(artifact, state=UsageOverrunApprovalState.APPROVED)
                self.repository.update_provider_usage_overrun_approval(activated)
                self.repository.append_audit(AuditEvent(
                    event_id=f"audit:usage-overrun-artifact:approve:{artifact.artifact_id}",
                    actor_id=approver_id, action="provider_usage_overrun_artifact.approve",
                    resource_type="provider_usage_overrun_approval",
                    resource_id=artifact.artifact_id, scope_key=request.scope_key,
                    outcome="approved",
                ))
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:decision:{request_id}",
                actor_id=approver_id, action="approval_request.final_decision",
                resource_type="approval_request", resource_id=request_id,
                scope_key=request.scope_key, outcome=target.value, reason=reason,
            ))
        return updated

    def withdraw_approval_request(self, request_id: str, *, actor_id: str, reason: str) -> ApprovalRequest:
        request = self._approval_request(request_id)
        if actor_id != request.requester_id:
            raise AccessDeniedError("Only the requester may withdraw this approval request")
        if ApprovalRequestStatus(request.status) not in {ApprovalRequestStatus.DRAFT, ApprovalRequestStatus.SUBMITTED, ApprovalRequestStatus.REVIEWED}:
            raise InvalidRecordError("This approval request can no longer be withdrawn")
        if not reason.strip():
            raise InvalidRecordError("Withdrawal requires a reason")
        from dataclasses import replace
        updated = replace(request, status=ApprovalRequestStatus.WITHDRAWN,
                          decision_reason=reason,
                          updated_at=datetime.now(timezone.utc).isoformat())
        with self.repository.transaction():
            self.repository.update_approval_request(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:withdraw:{request_id}",
                actor_id=actor_id, action="approval_request.withdraw",
                resource_type="approval_request", resource_id=request_id,
                scope_key=request.scope_key, outcome="withdrawn", reason=reason,
            ))
        return updated

    def revoke_provider_usage_overrun_approval(
        self, artifact_id: str, *, actor_id: str, reason: str,
    ) -> ProviderUsageOverrunApproval:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the configured Owner may revoke a usage-overrun approval")
        if not reason.strip():
            raise InvalidRecordError("Usage-overrun approval revocation requires a reason")
        artifact = self.repository.provider_usage_overrun_approvals.get(artifact_id)
        if artifact is None:
            raise RecordNotFoundError(f"Usage-overrun approval not found: {artifact_id}")
        request = self._approval_request(artifact.approval_request_id)
        if request.action != USAGE_OVERRUN_APPROVAL_ACTION or ApprovalRequestStatus(request.status) != ApprovalRequestStatus.APPROVED:
            raise AccessDeniedError("Only an Owner-approved exact usage-overrun request may be revoked")
        if artifact.state != UsageOverrunApprovalState.APPROVED:
            raise InvalidRecordError("Only an active approved artifact may be revoked")
        from dataclasses import replace
        revoked = replace(
            artifact, state=UsageOverrunApprovalState.REVOKED,
            revoked_at=datetime.now(timezone.utc).isoformat(),
            revocation_reason=reason,
        )
        with self.repository.transaction():
            self.repository.update_provider_usage_overrun_approval(revoked)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:usage-overrun-artifact:revoke:{artifact_id}",
                actor_id=actor_id, action="provider_usage_overrun_artifact.revoke",
                resource_type="provider_usage_overrun_approval",
                resource_id=artifact_id, scope_key=request.scope_key,
                outcome="revoked", reason=reason,
            ))
        return revoked

    def record_owner_approval(self, approval: ApprovalRecord) -> None:
        raise AccessDeniedError("Owner approvals must be completed through the approval request workflow")

    def _record_owner_approval(self, approval: ApprovalRecord) -> None:
        if approval.approver_id != self.owner_id or not approval.approved:
            raise AccessDeniedError("A valid explicit Owner approval is required")
        if approval.scope_key.startswith("business:"):
            business_id = approval.scope_key.removeprefix("business:")
            if not business_id or business_id not in self.repository.businesses:
                raise RecordNotFoundError("Approval Business scope does not exist")
        elif approval.scope_key.startswith("company:"):
            company_id = approval.scope_key.removeprefix("company:")
            if not company_id or company_id not in self.repository.companies:
                raise RecordNotFoundError("Approval Company scope does not exist")
        elif approval.scope_key.startswith("group:"):
            group_id = approval.scope_key.removeprefix("group:")
            if not group_id or group_id not in self.repository.groups:
                raise RecordNotFoundError("Approval Group scope does not exist")
        else:
            raise InvalidRecordError("Owner approval must identify an exact Group, Company or Business scope")
        definition = self.repository.permission_catalog.get(approval.action)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE:
            raise InvalidRecordError("Approval action is not an active catalogue permission")
        if not definition.owner_reserved:
            raise InvalidRecordError("Approval action is not classified as Owner-reserved")
        authority_rule = next((
            rule for rule in self.repository.authority_rules.values()
            if rule.action == approval.action and rule.scope_key == approval.scope_key
            and AuthorityRuleStatus(rule.status) == AuthorityRuleStatus.ACTIVE
        ), None)
        if authority_rule is None:
            raise AccessDeniedError("No active Owner-approved authority rule covers this action and business scope")
        if authority_rule.approver_type != "OWNER_ONLY":
            raise AccessDeniedError("Configured approver type is not supported by this authorization adapter")
        owner_employee_ids = self._owner_employee_ids()
        if approval.preparer_id in owner_employee_ids or approval.reviewer_id in owner_employee_ids:
            raise AccessDeniedError(
                "The Owner's linked workforce employee cannot prepare or review an Owner-finalized action"
            )
        if authority_rule.independent_review_required:
            if not approval.preparer_id or not approval.reviewer_id:
                raise AccessDeniedError("Authority rule requires recorded preparer and independent reviewer")
            if len({approval.preparer_id, approval.reviewer_id, approval.approver_id}) != 3:
                raise AccessDeniedError("Preparer, reviewer and final approver must be three distinct principals")
            if approval.preparer_id not in self.repository.employees or approval.reviewer_id not in self.repository.employees:
                raise AccessDeniedError("Preparer and reviewer must be registered workforce principals")
        with self.repository.transaction():
            self.repository.add_approval(approval)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:{approval.approval_id}", actor_id=approval.approver_id,
                action="approval.record", resource_type="approval",
                resource_id=approval.approval_id, scope_key=approval.scope_key,
                outcome="approved",
            ))
