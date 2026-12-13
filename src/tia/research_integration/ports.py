"""Ports for consuming D03 through its authorized Application Service only."""
from __future__ import annotations

from typing import Protocol

from group_foundation.models import Scope

from .contracts import ResearchReadPage


class D03ResearchReadPort(Protocol):
    """Consumer contract; implementations delegate to D03's application service.

    Implementations must not use D03 repositories, SQL connections, or model
    constructors as a substitute for an authorized D03 read operation.
    """

    def list_approved_sources(
        self,
        trusted_context: object,
        *,
        scope: Scope,
        purpose: str,
        correlation_id: str,
        cursor: str | None = None,
        page_size: int = 100,
    ) -> ResearchReadPage:
        ...

    def list_approved_source_coverage(
        self,
        trusted_context: object,
        *,
        scope: Scope,
        source_refs: tuple[tuple[str, int], ...],
        purpose: str,
        correlation_id: str,
        cursor: str | None = None,
        page_size: int = 100,
    ) -> ResearchReadPage:
        ...

    def read_active_project(
        self,
        trusted_context: object,
        *,
        scope: Scope,
        purpose: str,
        correlation_id: str,
        project_id: str,
    ) -> ResearchReadPage:
        ...

    def list_project_evidence(
        self,
        trusted_context: object,
        *,
        scope: Scope,
        purpose: str,
        correlation_id: str,
        project_id: str,
        cursor: str | None = None,
        page_size: int = 100,
    ) -> ResearchReadPage:
        ...
