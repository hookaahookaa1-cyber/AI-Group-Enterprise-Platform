"""Provider-neutral website inspection result contracts."""

from __future__ import annotations

from dataclasses import dataclass

from tia.evidence.models import EvidencePolarity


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
        if not self.requested_url.startswith(("https://", "http://")):
            raise ValueError("requested_url must be HTTP(S)")
        if not self.final_url.startswith(("https://", "http://")):
            raise ValueError("final_url must be HTTP(S)")
        if not self.facts:
            raise ValueError("Inspection must return at least one sourced fact")
        if any(not isinstance(item, ExtractedWebsiteFact) for item in self.facts):
            raise ValueError("facts must contain ExtractedWebsiteFact records")
