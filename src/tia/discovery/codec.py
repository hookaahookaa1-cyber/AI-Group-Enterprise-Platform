"""Portable JSON codec for TIA Discovery candidates."""
from __future__ import annotations

import json

from group_foundation.models import Scope
from tia.companies.models import CounterpartyRole

from .models import DiscoveryCandidate, DiscoveryCandidateStatus


def dump_discovery_candidate(item: DiscoveryCandidate) -> str:
    return json.dumps({
        "candidate_id": item.candidate_id,
        "request_id": item.request_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "legal_name": item.legal_name,
        "normalized_name": item.normalized_name,
        "country": item.country,
        "roles": [role.value for role in item.roles],
        "source_url": item.source_url,
        "source_name": item.source_name,
        "discovered_at": item.discovered_at,
        "website_url": item.website_url,
        "status": item.status.value,
    }, separators=(",", ":"), sort_keys=True)


def load_discovery_candidate(raw: str) -> DiscoveryCandidate:
    data = json.loads(raw)
    scope = data["scope"]
    return DiscoveryCandidate(
        candidate_id=data["candidate_id"],
        request_id=data["request_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        legal_name=data["legal_name"],
        normalized_name=data["normalized_name"],
        country=data["country"],
        roles=tuple(CounterpartyRole(item) for item in data["roles"]),
        source_url=data["source_url"],
        source_name=data["source_name"],
        discovered_at=data["discovered_at"],
        website_url=data.get("website_url"),
        status=DiscoveryCandidateStatus(data["status"]),
    )
