"""Owner decision adapter for TIA's exact Foundation search-disclosure requests.

This exposes the existing Foundation ApprovalRequest state machine to the TIA
workspace. It creates no parallel approval records and performs no provider I/O.
"""
from __future__ import annotations

from fastapi import Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError, InvalidRecordError, RecordNotFoundError
from group_foundation.search_disclosure_approval import SEARCH_DISCLOSURE_APPROVAL_ACTION
from .dependencies import require_csrf


class TIAResearchDisclosureDecisionInput(BaseModel):
    approved: bool = Field(strict=True)
    reason: str = Field(default="", max_length=2000)


def register_tia_research_approval_routes(app, tia_application) -> None:
    if tia_application is None or getattr(tia_application, "foundation", None) is None:
        raise ValueError("A Foundation-backed TIA application is required")

    foundation = tia_application.foundation

    async def decide_search_disclosure(
        approval_request_id: str,
        payload: TIAResearchDisclosureDecisionInput,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        """Record an explicit Owner decision on one exact Business-scoped disclosure."""
        try:
            # Validate the live authenticated Owner session before looking up the
            # request, so non-Owners cannot use this route as an ID-existence oracle.
            foundation._require_owner_context(context)
            record = foundation.repository.get_approval_request(approval_request_id)
            if record is None or record.action != SEARCH_DISCLOSURE_APPROVAL_ACTION:
                raise HTTPException(status_code=404, detail="tia_research_disclosure_not_found")
            if record.scope_key != f"business:{business_id}":
                raise HTTPException(status_code=404, detail="tia_research_disclosure_not_found")
            if len(record.evidence_refs) != 1 or not record.evidence_refs[0].startswith("evidence://"):
                raise HTTPException(status_code=409, detail="tia_research_disclosure_evidence_missing")
            evidence = foundation.repository.get_evidence_record_by_ref(record.evidence_refs[0])
            if (
                evidence is None
                or evidence.resource_type != "approval_request"
                or evidence.resource_id != approval_request_id
                or evidence.filename != "search-disclosure-approval.json"
                or evidence.uploaded_by != record.requester_id
                or getattr(evidence.status, "value", evidence.status) != "integrity_verified"
            ):
                raise HTTPException(status_code=409, detail="tia_research_disclosure_evidence_invalid")
            if not payload.approved and not payload.reason.strip():
                raise HTTPException(status_code=422, detail="rejection_reason_required")

            decided = foundation.access.decide_approval_request(
                approval_request_id,
                approver_id=context.principal.principal_id,
                approved=payload.approved,
                reason=payload.reason.strip(),
            )
            return {
                "approval_request_id": decided.request_id,
                "action": decided.action,
                "scope_key": decided.scope_key,
                "status": decided.status.value,
                "approver_id": decided.approver_id,
                "decision_reason": decided.decision_reason,
                "updated_at": decided.updated_at,
            }
        except HTTPException:
            raise
        except (AccessDeniedError, PermissionError) as exc:
            raise HTTPException(status_code=403, detail="tia_owner_approval_denied") from exc
        except RecordNotFoundError as exc:
            raise HTTPException(status_code=404, detail="tia_research_disclosure_not_found") from exc
        except InvalidRecordError as exc:
            raise HTTPException(status_code=409, detail="tia_research_disclosure_not_decidable") from exc
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail="invalid_tia_research_disclosure_decision") from exc

    app.add_api_route(
        "/api/v1/tia/research-disclosures/{approval_request_id}/decision",
        decide_search_disclosure,
        methods=["POST"],
        tags=["tia-research"],
    )
