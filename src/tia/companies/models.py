"""Counterparty master-data records for buyers, suppliers and related parties.

These are external commercial counterparties, not AI Group Company/Business
registry records or assumptions of legal-entity verification.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import unicodedata

from group_foundation.models import Scope


class CounterpartyRole(str, Enum):
    BUYER = "buyer"
    SUPPLIER = "supplier"
    MANUFACTURER = "manufacturer"
    EXPORTER = "exporter"
    IMPORTER = "importer"
    DISTRIBUTOR = "distributor"
    LOGISTICS_PROVIDER = "logistics_provider"


class CounterpartyStatus(str, Enum):
    DISCOVERED = "discovered"
    UNDER_REVIEW = "under_review"
    VERIFIED = "verified"
    REJECTED = "rejected"
    ARCHIVED = "archived"


def normalize_legal_name(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("legal_name is required")
    folded = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(folded.split())


@dataclass(frozen=True, slots=True)
class CounterpartyProfile:
    counterparty_id: str
    scope: Scope
    legal_name: str
    country: str
    roles: tuple[CounterpartyRole, ...]
    source_refs: tuple[str, ...]
    website_url: str | None = None
    status: CounterpartyStatus = CounterpartyStatus.DISCOVERED
    normalized_name: str = ""

    def __post_init__(self) -> None:
        for name in ("counterparty_id", "country"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise ValueError("An exact Group and Business scope is required")
        normalized = normalize_legal_name(self.legal_name)
        if self.normalized_name and self.normalized_name != normalized:
            raise ValueError("normalized_name must match the canonical legal name")
        object.__setattr__(self, "normalized_name", normalized)
        if not self.roles or any(not isinstance(role, CounterpartyRole) for role in self.roles):
            raise ValueError("At least one valid counterparty role is required")
        if not self.source_refs or any(not isinstance(ref, str) or not ref.strip() for ref in self.source_refs):
            raise ValueError("At least one traceable source reference is required")
        if self.website_url is not None and (
            not isinstance(self.website_url, str)
            or not self.website_url.startswith(("https://", "http://"))
        ):
            raise ValueError("website_url must be an HTTP(S) URL")
        if not isinstance(self.status, CounterpartyStatus):
            raise ValueError("status must be a CounterpartyStatus")
