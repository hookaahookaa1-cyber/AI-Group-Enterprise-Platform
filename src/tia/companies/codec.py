"""Portable JSON codec for TIA Counterparty records."""
from __future__ import annotations

import json

from group_foundation.models import Scope

from .models import CounterpartyProfile, CounterpartyRole, CounterpartyStatus


def dump_counterparty(item: CounterpartyProfile) -> str:
    return json.dumps({
        "counterparty_id": item.counterparty_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "legal_name": item.legal_name,
        "country": item.country,
        "roles": [role.value for role in item.roles],
        "source_refs": list(item.source_refs),
        "website_url": item.website_url,
        "status": item.status.value,
        "normalized_name": item.normalized_name,
    }, separators=(",", ":"), sort_keys=True)


def load_counterparty(raw: str) -> CounterpartyProfile:
    data = json.loads(raw)
    scope = data["scope"]
    return CounterpartyProfile(
        counterparty_id=data["counterparty_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        legal_name=data["legal_name"],
        country=data["country"],
        roles=tuple(CounterpartyRole(item) for item in data["roles"]),
        source_refs=tuple(data["source_refs"]),
        website_url=data.get("website_url"),
        status=CounterpartyStatus(data["status"]),
        normalized_name=data["normalized_name"],
    )
