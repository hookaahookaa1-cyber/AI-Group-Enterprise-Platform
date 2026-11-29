"""Persist website inspection observations as traceable TIA evidence."""

from __future__ import annotations

from uuid import uuid4

from tia.companies.models import CounterpartyProfile
from tia.evidence.models import EvidenceItem
from tia.evidence.sqlite_repository import SQLiteTIAEvidenceRepository
from .ports import WebsiteInspectionAdapter
from tia.provider_registry import ProviderKind, TIAProviderRegistry


class WebsiteInspectionError(ValueError):
    """Raised when a counterparty cannot be safely inspected or results are invalid."""


class WebsiteInspectionService:
    """Coordinates an adapter and evidence repository; does not fetch pages itself."""

    def __init__(self, evidence_repository: SQLiteTIAEvidenceRepository) -> None:
        self.evidence_repository = evidence_repository

    def inspect_with_provider(
        self, counterparty: CounterpartyProfile, registry: TIAProviderRegistry, *,
        provider_id: str, contract_version: str,
        required_capabilities: frozenset[str] = frozenset({"public_website_inspection"}),
        data_classification: str = "public",
    ) -> tuple[EvidenceItem, ...]:
        """Resolve a configured, ready public-site adapter before inspection."""
        registration = registry.resolve(
            kind=ProviderKind.WEBSITE_INSPECTION,
            provider_id=provider_id,
            contract_version=contract_version,
            required_capabilities=required_capabilities,
            data_classification=data_classification,
        )
        return self.inspect(counterparty, registration.adapter)

    def inspect(
        self, counterparty: CounterpartyProfile, adapter: WebsiteInspectionAdapter,
    ) -> tuple[EvidenceItem, ...]:
        if not isinstance(counterparty, CounterpartyProfile):
            raise TypeError("counterparty must be a CounterpartyProfile")
        if not counterparty.website_url:
            raise WebsiteInspectionError("Counterparty has no registered website URL")
        result = adapter.inspect(counterparty.website_url)
        if result.requested_url != counterparty.website_url:
            raise WebsiteInspectionError("Inspection result does not match the requested website")
        evidence: list[EvidenceItem] = []
        for fact in result.facts:
            item = EvidenceItem(
                evidence_id=f"WEB-{uuid4().hex}",
                scope=counterparty.scope,
                subject_type="counterparty",
                subject_id=counterparty.counterparty_id,
                claim_key=fact.claim_key,
                source_url=result.final_url,
                source_name=result.page_title,
                collected_at=result.inspected_at,
                observation=fact.observation,
                polarity=fact.polarity,
                source_context=fact.context,
            )
            self.evidence_repository.add_evidence(item)
            evidence.append(item)
        return tuple(evidence)
