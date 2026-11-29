"""Discovery result ingestion and deterministic duplicate suppression."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

from tia.requests.models import TradeRequest, TradeRequestStatus

from .models import CandidateSeed, DiscoveryCandidate
from .ports import DiscoveryAdapter
from .sqlite_repository import SQLiteDiscoveryRepository
from tia.provider_registry import ProviderKind, TIAProviderRegistry


class DiscoveryIngestionError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class DiscoveryRunResult:
    request_id: str
    accepted_count: int
    duplicate_count: int


class DiscoveryIngestionService:
    """Ingests sourced candidates; it does not search the web by itself."""

    def __init__(self, repository: SQLiteDiscoveryRepository) -> None:
        self.repository = repository

    def run_with_provider(
        self, request: TradeRequest, registry: TIAProviderRegistry, *,
        provider_id: str, contract_version: str,
        required_capabilities: frozenset[str] = frozenset({"company_search"}),
        data_classification: str = "public",
    ) -> DiscoveryRunResult:
        """Resolve a configured, ready adapter before starting discovery."""
        registration = registry.resolve(
            kind=ProviderKind.DISCOVERY,
            provider_id=provider_id,
            contract_version=contract_version,
            required_capabilities=required_capabilities,
            data_classification=data_classification,
        )
        return self.run(request, registration.adapter)

    def run(
        self, request: TradeRequest, adapter: DiscoveryAdapter,
    ) -> DiscoveryRunResult:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a TradeRequest")
        if request.status != TradeRequestStatus.IN_DISCOVERY:
            raise DiscoveryIngestionError("Only an In Discovery request can accept discovery results")
        accepted = 0
        duplicates = 0
        for seed in adapter.discover(request):
            if not isinstance(seed, CandidateSeed):
                raise DiscoveryIngestionError("Discovery adapters must return CandidateSeed records")
            candidate = DiscoveryCandidate.from_seed(
                candidate_id=f"DCR-{uuid4().hex}",
                request=request,
                seed=seed,
            )
            if self.repository.add(candidate):
                accepted += 1
            else:
                duplicates += 1
        return DiscoveryRunResult(
            request_id=request.request_id,
            accepted_count=accepted,
            duplicate_count=duplicates,
        )
