"""TIA read-back and Owner-only linking over D03-owned research projects/evidence."""
from __future__ import annotations

from uuid import uuid4
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from tia.application import TIAAuthorizationError, TIAResearchIntegrationError
from tia.capabilities.models import CapabilityFamily
from tia.companies.sqlite_repository import CounterpartyNotFound
from tia.evidence.repository import EvidenceNotFound
from group_foundation.errors import AccessDeniedError
from tia.research_integration.link_repository_port import ResearchProjectLinkConflict
from tia.requests.repository import TradeRequestNotFound
from .dependencies import get_trusted_context, require_csrf


class TIAProjectLinkCreateInput(BaseModel):
    project_id: str = Field(min_length=1, max_length=128, strict=True)


class TIACapabilityEvidencePreviewInput(BaseModel):
    counterparty_id: str = Field(min_length=1, max_length=128)
    evidence_id: str = Field(min_length=1, max_length=128)
    family: CapabilityFamily
    activity: str = Field(min_length=1, max_length=500)


TIA_D03_EVIDENCE_REVIEW_PURPOSE = "TIA claim evidence"


def _safe_source_url(value: str) -> str | None:
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            return None
        return value
    except (TypeError, ValueError):
        return None


def register_tia_d03_evidence_routes(app, tia_application) -> None:
    if tia_application is None:
        raise ValueError("TIA application is required")

    async def list_current_project_evidence(
        request_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        page_size: int = Query(default=50, ge=1, le=100),
        cursor: str | None = Query(default=None, max_length=2048),
        context=Depends(get_trusted_context),
    ):
        correlation_id = (
            request.headers.get("X-Correlation-ID")
            or request.headers.get("X-Request-ID")
            or f"tia-d03-evidence-{uuid4().hex}"
        )
        if (
            getattr(tia_application, "research_read_port", True) is None
            or getattr(tia_application, "research_project_links", True) is None
        ):
            raise HTTPException(status_code=503, detail="D03 evidence read is not configured")
        try:
            outcome = tia_application.list_current_d03_project_evidence_as(
                context,
                request_id=request_id,
                business_id=business_id,
                purpose=TIA_D03_EVIDENCE_REVIEW_PURPOSE,
                correlation_id=correlation_id,
                page_size=page_size,
                cursor=cursor,
            )
            link = outcome.project_link
            page = outcome.page
            items = []
            if page is not None:
                for item in page.items:
                    items.append({
                        "evidence_id": item.evidence_id,
                        "version": item.version,
                        "status": item.status.value,
                        "source_id": item.source_id,
                        "source_url": _safe_source_url(item.source_url),
                        "publisher": item.publisher,
                        "title": item.title,
                        "published_at": item.published_at,
                        "retrieved_at": item.retrieved_at,
                        "verified_by": item.verified_by,
                        "verified_at": item.verified_at,
                    })
            return {
                "request_id": outcome.request_id,
                "request_version": outcome.request_version,
                "link_status": outcome.link_status,
                "link_id": link.link_id if link else None,
                "project_id": link.project_id if link else None,
                "project_version": link.project_version if link else None,
                "page_outcome": page.outcome.value if page else None,
                "read_complete": bool(
                    page is not None
                    and page.outcome.value == "complete"
                    and page.terminal_page
                ),
                "terminal_page": page.terminal_page if page else None,
                "next_cursor": page.next_cursor if page else None,
                "items": items,
                "count": len(items),
            }
        except TIAAuthorizationError as exc:
            raise HTTPException(status_code=403, detail="TIA request or Business read is not authorized") from exc
        except TradeRequestNotFound as exc:
            raise HTTPException(status_code=404, detail="TIA request was not found in this Business scope") from exc
        except TIAResearchIntegrationError as exc:
            raise HTTPException(status_code=409, detail="Exact D03 project/evidence read could not be completed") from exc
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail="Invalid D03 evidence read request") from exc
        except Exception as exc:
            raise HTTPException(status_code=503, detail="D03 evidence read is unavailable") from exc

    async def preview_capability_evidence_provenance(
        request_id: str,
        payload: TIACapabilityEvidencePreviewInput,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        correlation_id = (
            request.headers.get("X-Correlation-ID")
            or request.headers.get("X-Request-ID")
            or f"tia-capability-provenance-{uuid4().hex}"
        )
        try:
            outcome = tia_application.preview_capability_evidence_provenance_as(
                context,
                request_id=request_id,
                business_id=business_id,
                counterparty_id=payload.counterparty_id,
                evidence_id=payload.evidence_id,
                family=payload.family,
                activity=payload.activity,
                correlation_id=correlation_id,
            )
            provenance = outcome.provenance_link
            return {
                "request_id": outcome.request_id,
                "request_version": outcome.request_version,
                "link_status": outcome.link_status,
                "page_outcome": outcome.page_outcome,
                "assertion_id": outcome.assertion.assertion_id,
                "counterparty_id": outcome.assertion.counterparty_id,
                "claim_key": outcome.assertion.claim_key,
                "family": outcome.assertion.family.value,
                "activity": outcome.assertion.activity,
                "assessment_state": outcome.assertion.assessment_state.value,
                "persisted": False,
                "has_exact_source_evidence": bool(provenance and provenance.has_exact_source_evidence),
                "source_links": [{
                    "tia_evidence_id": item.tia_evidence_id,
                    "d03_evidence": [{
                        "evidence_id": record.evidence_id,
                        "version": record.version,
                        "status": record.status.value,
                        "source_id": record.source_id,
                        "publisher": record.publisher,
                        "title": record.title,
                        "published_at": record.published_at,
                        "retrieved_at": record.retrieved_at,
                        "verified_by": record.verified_by,
                        "verified_at": record.verified_at,
                    } for record in item.d03_evidence],
                } for item in provenance.source_links] if provenance else [],
                "gaps": list(outcome.gaps),
                "warnings": list(provenance.warnings) if provenance else [],
            }
        except (AccessDeniedError, TIAAuthorizationError, PermissionError) as exc:
            raise HTTPException(status_code=403, detail="TIA counterparty, request or D03 evidence read is not authorized") from exc
        except (TradeRequestNotFound, CounterpartyNotFound) as exc:
            raise HTTPException(status_code=404, detail="TIA request or counterparty was not found in this Business scope") from exc
        except EvidenceNotFound as exc:
            raise HTTPException(status_code=404, detail="TIA evidence record was not found for this counterparty") from exc
        except TIAResearchIntegrationError as exc:
            raise HTTPException(status_code=409, detail="Exact D03 evidence provenance preview could not be completed") from exc
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail="Invalid TIA capability evidence provenance request") from exc
        except Exception as exc:
            raise HTTPException(status_code=503, detail="TIA capability evidence provenance preview is unavailable") from exc

    async def create_d03_project_link(
        request_id: str,
        payload: TIAProjectLinkCreateInput,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        if (
            getattr(tia_application, "research_read_port", True) is None
            or getattr(tia_application, "research_project_links", True) is None
        ):
            raise HTTPException(status_code=503, detail="D03 project linking is not configured")
        if payload.project_id != payload.project_id.strip():
            raise HTTPException(status_code=422, detail="D03 project ID must be exact and contain no surrounding whitespace")
        correlation_id = (
            request.headers.get("X-Correlation-ID")
            or request.headers.get("X-Request-ID")
            or f"tia-d03-link-{uuid4().hex}"
        )
        try:
            outcome = tia_application.link_d03_project_as(
                context,
                request_id=request_id,
                business_id=business_id,
                project_id=payload.project_id,
                correlation_id=correlation_id,
            )
            link = outcome.project_link
            return {
                "link_id": link.link_id,
                "request_id": link.request_id,
                "request_version": link.request_version,
                "project_id": link.project_id,
                "project_version": link.project_version,
                "created_by": link.created_by,
                "created_at": link.created_at,
                "created": outcome.created,
            }
        except HTTPException:
            raise
        except (AccessDeniedError, TIAAuthorizationError, PermissionError) as exc:
            raise HTTPException(status_code=403, detail="Only the authenticated Owner can link a D03 project") from exc
        except TradeRequestNotFound as exc:
            raise HTTPException(status_code=404, detail="TIA request was not found in this Business scope") from exc
        except ResearchProjectLinkConflict as exc:
            raise HTTPException(status_code=409, detail="TIA request or D03 project version is already linked elsewhere") from exc
        except TIAResearchIntegrationError as exc:
            raise HTTPException(status_code=409, detail="D03 project is not eligible for this exact TIA request version") from exc
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail="Invalid D03 project link request") from exc
        except Exception as exc:
            raise HTTPException(status_code=503, detail="D03 project link is unavailable") from exc

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/capability-evidence-provenance",
        preview_capability_evidence_provenance,
        methods=["POST"],
        tags=["tia-research"],
    )

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/d03-project-link",
        create_d03_project_link,
        methods=["POST"],
        tags=["tia-research"],
    )

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/d03-evidence",
        list_current_project_evidence,
        methods=["GET"],
        tags=["tia-research"],
    )
