"""Provider-neutral TIA-owned D03 project-version link repository contract."""
from __future__ import annotations
from typing import Protocol, runtime_checkable
from group_foundation.models import Scope
from .link_models import ResearchProjectLink

class ResearchProjectLinkRepositoryError(RuntimeError):
    """Base persistence error for immutable D03 project references."""
class ResearchProjectLinkConflict(ResearchProjectLinkRepositoryError):
    """A request or D03 project version is already bound differently."""

@runtime_checkable
class ResearchProjectLinkRepository(Protocol):
    def create(self, link: ResearchProjectLink) -> tuple[ResearchProjectLink, bool]: ...
    def get_for_request(self, *, request_id: str, request_version: int, scope: Scope) -> ResearchProjectLink | None: ...
    def list_for_request(self, *, request_id: str, scope: Scope) -> tuple[ResearchProjectLink, ...]: ...
    def get_for_project(self, *, project_id: str, project_version: int, scope: Scope) -> ResearchProjectLink | None: ...
