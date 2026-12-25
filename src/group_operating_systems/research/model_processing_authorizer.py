"""Repository-backed, fail-closed D03 model-processing approval authorizer.

This is a provider-neutral implementation over append-only D03 approval records.
It does not fetch external policy documents or transfer evidence bytes.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from group_foundation.models import Scope

from .model_processing_policy import (
    MODEL_PROCESSING_PURPOSE,
    UNPAID_EXTERNAL_MODEL_DESTINATION,
    ModelProcessingSourceAuthorization,
    ModelProcessingTransferApprovalError,
    ProviderTransferDisposition,
)
from .models import (
    ModelProcessingTransferApproval,
    ModelProcessingTransferApprovalRevocation,
    ResearchStatus,
)


class D03RepositoryModelProcessingSourceAuthorizer:
    """Authorize only one unrevoked, qualified, exact-snapshot D03 approval."""

    authorizer_id = "d03_repository_model_processing_approval"

    def __init__(self, *, repository, approval_verifier, qualified_reviewer, clock: Callable[[], str]):
        if not callable(getattr(repository, "list_for_scope", None)):
            raise TypeError("D03 scoped repository is required")
        if not callable(getattr(approval_verifier, "verify_approved_request", None)):
            raise TypeError("Foundation approval verifier is required")
        if not callable(getattr(qualified_reviewer, "is_qualified_reviewer", None)):
            raise TypeError("Qualified reviewer verifier is required")
        if not callable(clock):
            raise TypeError("UTC clock is required")
        self.repository = repository
        self.approval_verifier = approval_verifier
        self.qualified_reviewer = qualified_reviewer
        self.clock = clock

    @staticmethod
    def _parse_utc(value: str) -> datetime:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
            raise ValueError("UTC timestamp required")
        return parsed.astimezone(timezone.utc)

    def authorize_model_processing_source(
        self,
        context,
        *,
        source_id: str,
        source_version: int,
        scope: Scope,
        project_id: str,
        project_version: int,
        evidence_ids: tuple[str, ...],
        evidence_versions: tuple[int, ...],
        evidence_content_hashes: tuple[str, ...],
        destination_class: str,
        correlation_id: str,
    ) -> ModelProcessingSourceAuthorization:
        del context, correlation_id
        if (
            not isinstance(scope, Scope)
            or not isinstance(source_id, str) or not source_id.strip()
            or isinstance(source_version, bool) or not isinstance(source_version, int) or source_version < 1
            or not isinstance(project_id, str) or not project_id.strip()
            or isinstance(project_version, bool) or not isinstance(project_version, int) or project_version < 1
            or not isinstance(evidence_ids, tuple) or not evidence_ids or len(evidence_ids) > 50
            or not isinstance(evidence_versions, tuple) or len(evidence_versions) != len(evidence_ids)
            or not isinstance(evidence_content_hashes, tuple) or len(evidence_content_hashes) != len(evidence_ids)
            or destination_class != UNPAID_EXTERNAL_MODEL_DESTINATION
        ):
            raise ModelProcessingTransferApprovalError("Exact model-processing snapshot is required")

        try:
            now = self._parse_utc(self.clock())
            approvals = self.repository.list_for_scope(
                "model_processing_transfer_approval", scope, limit=500,
            )
            revocations = self.repository.list_for_scope(
                "model_processing_transfer_revocation", scope, limit=500,
            )
        except Exception as exc:
            raise ModelProcessingTransferApprovalError("D03 approval records are unavailable") from exc
        if len(approvals) >= 500 or len(revocations) >= 500:
            raise ModelProcessingTransferApprovalError("D03 approval history exceeds the bounded authorization read")

        revoked_ids = {
            item.approval_id for item in revocations
            if isinstance(item, ModelProcessingTransferApprovalRevocation)
        }
        exact_matches = []
        for approval in approvals:
            if not isinstance(approval, ModelProcessingTransferApproval):
                raise ModelProcessingTransferApprovalError("D03 approval record type is invalid")
            if (
                approval.status is not ResearchStatus.APPROVED
                or approval.approval_id in revoked_ids
                or approval.source_id != source_id
                or approval.source_version != source_version
                or approval.scope != scope
                or approval.project_id != project_id
                or approval.project_version != project_version
                or approval.evidence_ids != evidence_ids
                or approval.evidence_versions != evidence_versions
                or approval.evidence_content_hashes != evidence_content_hashes
                or approval.purpose != MODEL_PROCESSING_PURPOSE
                or approval.destination_class != destination_class
            ):
                continue
            try:
                issued = self._parse_utc(approval.approved_at)
                expires = self._parse_utc(approval.expires_at)
            except (TypeError, ValueError):
                continue
            if not issued <= now < expires:
                continue
            exact_matches.append(approval)

        if len(exact_matches) != 1:
            raise ModelProcessingTransferApprovalError(
                "Exactly one current, unrevoked D03 approval for the exact evidence snapshot is required"
            )
        approval = exact_matches[0]
        try:
            owner_approval_verified = self.approval_verifier.verify_approved_request(
                approval.approval_ref,
                task_id=approval.approval_id,
                scope=scope,
            )
            reviewer_qualified = self.qualified_reviewer.is_qualified_reviewer(
                approval.approved_by,
                review_type="model_processing_transfer",
                scope=scope,
            )
        except Exception as exc:
            raise ModelProcessingTransferApprovalError("D03 approval verification is unavailable") from exc
        if owner_approval_verified is not True or reviewer_qualified is not True:
            raise ModelProcessingTransferApprovalError("D03 transfer approval or reviewer qualification is not verified")

        return ModelProcessingSourceAuthorization(
            authorization_ref=f"d03-model-processing-approval:{approval.approval_id}",
            authorizer_id=self.authorizer_id,
            source_id=approval.source_id,
            source_version=approval.source_version,
            scope=approval.scope,
            project_id=approval.project_id,
            project_version=approval.project_version,
            evidence_ids=approval.evidence_ids,
            evidence_versions=approval.evidence_versions,
            evidence_content_hashes=approval.evidence_content_hashes,
            purpose=approval.purpose,
            destination_class=approval.destination_class,
            disposition=ProviderTransferDisposition.ALLOW,
            policy_verification_ref=approval.policy_verification_ref,
            verified_evidence_refs=approval.policy_evidence_refs,
            issued_at=approval.approved_at,
            expires_at=approval.expires_at,
        )
