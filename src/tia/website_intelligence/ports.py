"""Website inspection adapter contract; no browser provider is selected here."""

from __future__ import annotations

from typing import Protocol

from .models import WebsiteInspectionResult


class WebsiteInspectionAdapter(Protocol):
    """An approved adapter for public website inspection.

    Implementations must respect site terms and access controls, enforce
    redirect/SSRF protections (including private, loopback and link-local
    destinations), apply bounded time/size limits, and never bypass CAPTCHA,
    authentication or technical restrictions.
    """

    def inspect(self, url: str) -> WebsiteInspectionResult:
        """Return structured facts with source URL and inspection timestamp."""
        ...
