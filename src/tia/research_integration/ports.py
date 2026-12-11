"""Ports for consuming D03 through its authorized Application Service only."""
from __future__ import annotations

from typing import Protocol

from group_foundation.models import Scope

from .contracts import ResearchReadPage, SourceCoverageQuery


class D03ResearchReadPort(Protocol):
    """Consumer contract; an implementation must delegate to D03's service.

    Implementations must not use D03 repositories, SQL connections, or model
    constructors as a substitute for an authorized D03 read operation.
    """

    def list_approved_sources(
        self,
        trusted_context: object,
        *,
        scope: Scope,
        purpose: str,
        query: SourceCoverageQuery,
        cursor: str | None,
        page_size: int,
    ) -> ResearchReadPage:
        ...

    def get_project(
        self,
        trusted_context: object,
        *,
        scope: Scope,
        purpose: str,
        project_id: str,
    ) -> ResearchReadPage:
        ...

    def list_project_evidence(
        self,
        trusted_context: object,
        *,
        scope: Scope,
        purpose: str,
        project_id: str,
        cursor: str | None,
        page_size: int,
    ) -> ResearchReadPage:
        ...
