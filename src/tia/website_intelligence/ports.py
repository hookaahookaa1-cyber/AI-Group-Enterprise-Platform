"""Website inspection adapter contract; no browser provider is selected here."""

from __future__ import annotations

from typing import Protocol

from .models import WebsiteInspectionContent, WebsitePageDocument


class WebsiteInspectionAdapter(Protocol):
    """A parser adapter that never receives a destination URL.

    Network access is performed by the pinned website fetcher. External
    browser adapters are unsupported; adapters receive only bounded HTML.
    """

    def inspect_document(
        self, document: WebsitePageDocument, *, idempotency_key: str | None = None,
    ) -> WebsiteInspectionContent:
        """Return structured facts from fetched HTML without fetching URLs."""
        ...
