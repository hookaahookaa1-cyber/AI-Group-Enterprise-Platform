"""Immutable TIA-owned reference to one exact D03 project version."""
from __future__ import annotations
from dataclasses import dataclass
from group_foundation.models import Scope

@dataclass(frozen=True, slots=True)
class ResearchProjectLink:
    link_id: str
    request_id: str
    request_version: int
    project_id: str
    project_version: int
    scope: Scope
    created_by: str
    created_at: str

    def __post_init__(self) -> None:
        for name in ("link_id", "request_id", "project_id", "created_by", "created_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if not self.scope.group_id or not self.scope.company_id or not self.scope.business_id:
            raise ValueError("Group, Company and Business scope are all required")
        for name in ("request_version", "project_version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
