"""Shared row/value codec for TIA-owned immutable D03 project-version references."""
from __future__ import annotations
from group_foundation.models import Scope
from .link_repository import ResearchProjectLink

def link_values(link: ResearchProjectLink) -> tuple:
    return (
        link.link_id, link.request_id, link.request_version, link.project_id,
        link.project_version, link.scope.group_id, link.scope.company_id,
        link.scope.business_id, link.created_by, link.created_at,
    )

def link_from_row(row) -> ResearchProjectLink:
    return ResearchProjectLink(
        link_id=row[0], request_id=row[1], request_version=row[2],
        project_id=row[3], project_version=row[4],
        scope=Scope(row[5], company_id=row[6], business_id=row[7]),
        created_by=row[8], created_at=row[9],
    )
