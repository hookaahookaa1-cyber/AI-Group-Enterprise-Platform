"""Provider-neutral discovery candidate records."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import unicodedata
from urllib.parse import urlsplit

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
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _validate_source_url(value: str, field: str) -> None:
    """Require an absolute HTTP(S) reference without ambiguous URL syntax."""
    if value != value.strip() or any(character.isspace() for character in value):
        raise ValueError(f"{field} must be a valid HTTP(S) URL without whitespace")
    try:
        parsed = urlsplit(value)
        _ = parsed.port
    except ValueError as exc:
        raise ValueError(f"{field} must be a valid HTTP(S) URL") from exc
    if (
        parsed.scheme.lower() not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError(f"{field} must be an HTTP(S) URL with a host and no embedded credentials")


def _validate_timestamp(value: str, field: str) -> None:
    """Require an ISO-8601 timestamp with an explicit UTC offset."""
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include an explicit UTC offset")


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
        _validate_source_url(self.source_url, "source_url")
        if self.website_url is not None:
            if not isinstance(self.website_url, str) or not self.website_url.strip():
                raise ValueError("website_url must be null or a non-empty string")
            _validate_source_url(self.website_url, "website_url")
        _validate_timestamp(self.discovered_at, "discovered_at")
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
