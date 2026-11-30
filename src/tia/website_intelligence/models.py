"""Provider-neutral website inspection result contracts."""

from __future__ import annotations

from dataclasses import dataclass

from tia.evidence.models import EvidencePolarity


@dataclass(frozen=True, slots=True)
class WebsitePageDocument:
    """Bounded HTML supplied to a parser without any destination URL metadata."""

    content_type: str
    body: bytes

    def __post_init__(self) -> None:
        if self.content_type not in {"text/html", "application/xhtml+xml"}:
            raise ValueError("content_type must identify HTML")
        if not isinstance(self.body, bytes) or not self.body:
            raise ValueError("body must contain HTML bytes")


@dataclass(frozen=True, slots=True)
class ExtractedWebsiteFact:
    claim_key: str
    observation: str
    polarity: EvidencePolarity
    context: str = ""

    def __post_init__(self) -> None:
        for name in ("claim_key", "observation"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.polarity, EvidencePolarity):
            raise ValueError("polarity must be an EvidencePolarity")


@dataclass(frozen=True, slots=True)
class WebsiteInspectionContent:
    """Facts extracted from an already-fetched page; contains no URL fields."""

    page_title: str
    inspected_at: str
    facts: tuple[ExtractedWebsiteFact, ...]

    def __post_init__(self) -> None:
        for name in ("page_title", "inspected_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not self.facts:
            raise ValueError("Inspection must return at least one sourced fact")
        if any(not isinstance(item, ExtractedWebsiteFact) for item in self.facts):
            raise ValueError("facts must contain ExtractedWebsiteFact records")


@dataclass(frozen=True, slots=True)
class WebsiteInspectionResult:
    requested_url: str
    final_url: str
    page_title: str
    inspected_at: str
    facts: tuple[ExtractedWebsiteFact, ...]

    def __post_init__(self) -> None:
        for name in ("requested_url", "final_url", "page_title", "inspected_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not self.requested_url.lower().startswith(("https://", "http://")):
            raise ValueError("requested_url must be HTTP(S)")
        if not self.final_url.lower().startswith(("https://", "http://")):
            raise ValueError("final_url must be HTTP(S)")
        if not self.facts:
            raise ValueError("Inspection must return at least one sourced fact")
        if any(not isinstance(item, ExtractedWebsiteFact) for item in self.facts):
            raise ValueError("facts must contain ExtractedWebsiteFact records")
