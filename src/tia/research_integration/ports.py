"""Ports for consuming D03 through its authorized Application Service only."""
from __future__ import annotations

from typing import Protocol

from group_foundation.models import Scope

from .contracts import D03SourcePolicyVerificationReceipt, ResearchReadPage
from group_operating_systems.research.retrieval_policy import SourceRetrievalAuthorizationGrant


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

    def list_project_findings(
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
        """Read only independently reviewed D03 findings for an exact active project."""
        ...

    def read_research_source(
        self,
        trusted_context: object,
        *,
        scope: Scope,
        source_id: str,
        purpose: str,
        correlation_id: str,
    ) -> ResearchReadPage:
        """Read exact REVIEWED/APPROVED source identity and provenance; no fetch grant."""
        ...

    def read_approved_source(
        self,
        trusted_context: object,
        *,
        scope: Scope,
        source_id: str,
        expected_source_version: int,
        purpose: str,
        correlation_id: str,
    ) -> ResearchReadPage:
        """Read exact D03-approved source policy metadata; never grants permission."""
        ...

    def verify_source_policy_for_use(
        self,
        trusted_context: object,
        *,
        scope: Scope,
        source_id: str,
        expected_source_version: int,
        purpose: str,
        correlation_id: str,
    ) -> D03SourcePolicyVerificationReceipt:
        """Return an exact, fresh D03 source-policy receipt; never authorizes model transfer."""
        ...

    def read_source_retrieval_grant(
        self,
        trusted_context: object,
        *,
        grant_id: str,
        source_id: str,
        source_version: int,
        scope: Scope,
        purpose: str,
        correlation_id: str,
    ) -> SourceRetrievalAuthorizationGrant | None:
        ...
