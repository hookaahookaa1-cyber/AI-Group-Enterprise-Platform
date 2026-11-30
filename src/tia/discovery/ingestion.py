"""Discovery result ingestion and deterministic duplicate suppression."""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
from collections.abc import Mapping
from uuid import uuid4

from tia.requests.models import TradeRequest, TradeRequestStatus
from tia.companies.models import CounterpartyRole
from tia.provider_registry import ProviderKind, TIAProviderRegistry
from tia.agents.execution import AgentExecutionContext
from tia.agents.tool_broker import ToolBroker
from tia.provider_tool_adapters import (
    PublicDiscoveryProfile, provider_tool_id, serialize_public_discovery_profile,
)

from .models import CandidateSeed, DiscoveryCandidate
from .ports import DiscoveryAdapter
from .sqlite_repository import SQLiteDiscoveryRepository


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

    async def run_with_provider(
        self, request: TradeRequest, registry: TIAProviderRegistry, *,
        provider_id: str, contract_version: str,
        broker: ToolBroker, context: AgentExecutionContext,
        required_capabilities: frozenset[str] = frozenset({"company_search"}),
        data_classification: str = "public",
    ) -> DiscoveryRunResult:
        """Resolve and invoke a registered provider exclusively through ToolBroker."""
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a TradeRequest")
        if request.status != TradeRequestStatus.IN_DISCOVERY:
            raise DiscoveryIngestionError("Only an In Discovery request can accept discovery results")
        if data_classification != "public":
            raise DiscoveryIngestionError("Only public trade-request data may be sent to registered providers")
        if not isinstance(context, AgentExecutionContext):
            raise TypeError("A Foundation-authorized AgentExecutionContext is required")
        required_export_constraints = {"provider.data_classification:public", "provider.external_transfer:approved"}
        if not required_export_constraints.issubset(set(context.task.constraints)):
            raise DiscoveryIngestionError("Provider use requires task-approved public data classification and external-transfer constraints")
        if context.role.role_id != "tia.agent.discovery":
            raise DiscoveryIngestionError("Only the TIA discovery role may invoke discovery providers")
        task_scope = context.task.scope
        if (
            task_scope.group_id != request.scope.group_id
            or task_scope.business_id != request.scope.business_id
            or (request.scope.company_id is not None and request.scope.company_id != task_scope.company_id)
            or context.task.request_id != request.request_id
        ):
            raise DiscoveryIngestionError("Task scope and request identity must match the discovery request")
        # Persist candidates under the exact Foundation-authorized scope, including Company.
        request = replace(request, scope=task_scope)
        registration = registry.resolve(
            kind=ProviderKind.DISCOVERY, provider_id=provider_id,
            contract_version=contract_version, required_capabilities=required_capabilities,
            data_classification=data_classification,
        )
        tool_id = provider_tool_id(registration)
        suffix = hashlib.sha256(
            f"{provider_id}|{contract_version}|{request.request_id}|{request.version}".encode()
        ).hexdigest()[:24]
        try:
            public_profile = PublicDiscoveryProfile(
                search_terms=context.task.input_payload["public_search_terms"],
                target_countries=tuple(context.task.input_payload.get("public_target_countries", ())),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise DiscoveryIngestionError("Task must contain an approved bounded public discovery profile") from exc
        result = await broker.invoke(
            context, tool_id, serialize_public_discovery_profile(public_profile),
            idempotency_key=f"{context.task.idempotency_key}:discovery:{suffix}",
        )
        if result.tool_id != tool_id or result.output_contract != "TIA.CandidateSeedSet.v1":
            raise DiscoveryIngestionError("Governed provider result does not match the selected tool contract")
        if result.payload.get("provider_id") != provider_id or result.payload.get("contract_version") != contract_version:
            raise DiscoveryIngestionError("Provider identity/version does not match the selected registration")
        raw_seeds = result.payload.get("seeds")
        if not isinstance(raw_seeds, (list, tuple)):
            raise DiscoveryIngestionError("Governed provider returned an invalid candidate collection")
        seeds: list[CandidateSeed] = []
        try:
            for item in raw_seeds:
                if not isinstance(item, Mapping):
                    raise TypeError
                seeds.append(CandidateSeed(
                    legal_name=item["legal_name"], country=item["country"],
                    roles=tuple(CounterpartyRole(value) for value in item["roles"]),
                    source_url=item["source_url"], source_name=item["source_name"],
                    discovered_at=item["discovered_at"], website_url=item.get("website_url"),
                ))
        except (KeyError, TypeError, ValueError) as exc:
            raise DiscoveryIngestionError("Governed provider returned invalid CandidateSeed data") from exc
        class _ValidatedSeeds:
            def discover(self, _request):
                return iter(seeds)
        return self.run(request, _ValidatedSeeds())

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
