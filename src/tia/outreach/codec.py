"""Portable JSON codec for TIA RFQ draft records."""
from __future__ import annotations

import json
from decimal import Decimal

from group_foundation.models import Scope

from .models import RFQDraft, RFQStatus


def dump_rfq(item: RFQDraft) -> str:
    return json.dumps({
        "rfq_id": item.rfq_id,
        "request_id": item.request_id,
        "counterparty_id": item.counterparty_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "subject": item.subject,
        "body": item.body,
        "requested_quantity_tonnes": str(item.requested_quantity_tonnes),
        "requested_delivery_terms": item.requested_delivery_terms,
        "destination_port": item.destination_port,
        "requested_documents": list(item.requested_documents),
        "open_questions": list(item.open_questions),
        "created_by": item.created_by,
        "created_at": item.created_at,
        "reply_by": item.reply_by,
        "updated_at": item.updated_at,
        "version": item.version,
        "status": item.status.value,
        "approval_request_id": item.approval_request_id,
    }, separators=(",", ":"), sort_keys=True)


def load_rfq(raw: str) -> RFQDraft:
    data = json.loads(raw)
    scope = data["scope"]
    return RFQDraft(
        rfq_id=data["rfq_id"],
        request_id=data["request_id"],
        counterparty_id=data["counterparty_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        subject=data["subject"],
        body=data["body"],
        requested_quantity_tonnes=Decimal(data["requested_quantity_tonnes"]),
        requested_delivery_terms=data["requested_delivery_terms"],
        destination_port=data["destination_port"],
        requested_documents=tuple(data["requested_documents"]),
        open_questions=tuple(data["open_questions"]),
        created_by=data["created_by"],
        created_at=data["created_at"],
        reply_by=data.get("reply_by"),
        updated_at=data.get("updated_at", ""),
        version=data["version"],
        status=RFQStatus(data["status"]),
        approval_request_id=data.get("approval_request_id"),
    )
