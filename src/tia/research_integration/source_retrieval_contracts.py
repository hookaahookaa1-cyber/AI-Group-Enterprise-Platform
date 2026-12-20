"""Exact D03-approved source retrieval metadata for TIA policy evaluation.

This contract exposes D03-owned source policy fields through the authorized
application-service read boundary. It is descriptive only: it does not grant
retrieval permission, interpret retrieval_mode, or authorize HTTP/provider use.
"""
from __future__ import annotations

from dataclasses import dataclass

from group_foundation.models import Scope


@dataclass(frozen=True, slots=True)
class ApprovedSourceRetrievalMetadata:
    """Immutable exact-version metadata; never treat APPROVED as fetch permission."""

    source_id: str
    source_version: int
    scope: Scope
    source_locator: str
    retrieval_mode: str
    rate_limit_per_minute: int
    permitted_use: str
    terms_ref: str
    license_ref: str
    access_policy_ref: str
    robots_policy_ref: str
    trust_tier: str
    reviewed_by: str
    reviewed_at: str
    owner_approval_ref: str

    def __post_init__(self) -> None:
        for name in (
            "source_id", "source_locator", "retrieval_mode", "permitted_use",
            "terms_ref", "license_ref", "access_policy_ref", "robots_policy_ref",
            "trust_tier", "reviewed_by", "reviewed_at", "owner_approval_ref",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if isinstance(self.rate_limit_per_minute, bool) or not isinstance(self.rate_limit_per_minute, int) or self.rate_limit_per_minute < 1:
            raise ValueError("rate_limit_per_minute must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
