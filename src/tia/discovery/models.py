"""Provider-neutral discovery candidate records."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from group_foundation.models import Scope
from tia.companies.models import CounterpartyRole, normalize_legal_name
from tia.requests.models import TradeRequest


class DiscoveryCandidateStatus(str, Enum):
    DISCOVERED = "discovered"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    DUPLICATE = "duplicate"


def normalize_country_identity(value: str) -> str:
    """Normalize country spelling conservatively for candidate deduplication.

    This intentionally does not resolve aliases, ISO codes or historical names.
    For example, "Peru" and " PERU " match, while "PE" remains distinct.
    """
    if not isinstance(value, str) or not value.strip():
        raise ValueError("country is required")
    import unicodedata

    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


@dataclass(frozen=True, slots=True)
class CandidateSeed:
    legal_name: str
    country: str
    roles: tuple[CounterpartyRole, ...]
    source_url: str
    source_name: str
    discovered_at: str
    website_url: str | None = None

    def __post_init__(self) -> None:
        normalize_legal_name(self.legal_name)
        for name in ("country", "source_url", "source_name", "discovered_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        normalize_country_identity(self.country)
        if not self.source_url.startswith(("https://", "http://")):
            raise ValueError("source_url must be HTTP(S)")
        if self.website_url is not None and not self.website_url.startswith(("https://", "http://")):
            raise ValueError("website_url must be HTTP(S)")
        if not self.roles or any(not isinstance(role, CounterpartyRole) for role in self.roles):
            raise ValueError("At least one valid counterparty role is required")


@dataclass(frozen=True, slots=True)
class DiscoveryCandidate:
    candidate_id: str
    request_id: str
    scope: Scope
    legal_name: str
    normalized_name: str
    country: str
    roles: tuple[CounterpartyRole, ...]
    source_url: str
    source_name: str
    discovered_at: str
    website_url: str | None = None
    status: DiscoveryCandidateStatus = DiscoveryCandidateStatus.DISCOVERED

    @classmethod
    def from_seed(
        cls, *, candidate_id: str, request: TradeRequest, seed: CandidateSeed,
    ) -> "DiscoveryCandidate":
        return cls(
            candidate_id=candidate_id,
            request_id=request.request_id,
            scope=request.scope,
            legal_name=seed.legal_name.strip(),
            normalized_name=normalize_legal_name(seed.legal_name),
            country=seed.country.strip(),
            roles=seed.roles,
            source_url=seed.source_url,
            source_name=seed.source_name,
            discovered_at=seed.discovered_at,
            website_url=seed.website_url,
        )
