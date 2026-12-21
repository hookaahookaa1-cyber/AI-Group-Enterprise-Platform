"""Persist website inspection observations as traceable TIA evidence."""

from __future__ import annotations

from uuid import uuid4
from collections.abc import Callable
from dataclasses import replace
import hashlib
from collections.abc import Mapping

from tia.companies.models import CounterpartyProfile
from tia.evidence.models import EvidenceItem, EvidencePolarity
from tia.evidence.repository import TIAEvidenceRepository, EvidenceAlreadyExists
from .ports import WebsiteInspectionAdapter
from .html_parser import BasicHTMLWebsiteInspectionAdapter
from .models import (
    ExtractedWebsiteFact, WebsiteInspectionContent, WebsiteInspectionResult,
    WebsitePageDocument,
)
from .pinned_http import PinnedWebsiteHTTPFetcher
from tia.provider_registry import ProviderKind, TIAProviderRegistry
from tia.agents.execution import AgentExecutionContext
from tia.agents.tool_broker import ToolBroker
from tia.provider_tool_adapters import provider_tool_id, serialize_website_url
from tia.research_integration.source_retrieval_contracts import AuthorizedHTTPRetrieval


class WebsiteInspectionError(ValueError):
    """Raised when a counterparty cannot be safely inspected or results are invalid."""


class WebsiteInspectionService:
    """Fetches public pages safely, delegates parsing, and persists evidence."""

    def __init__(
        self, evidence_repository: TIAEvidenceRepository, *,
        fetcher: PinnedWebsiteHTTPFetcher | None = None,
        retrieval_authorizer: Callable[[CounterpartyProfile, object], AuthorizedHTTPRetrieval] | None = None,
    ) -> None:
        if fetcher is not None and type(fetcher) is not PinnedWebsiteHTTPFetcher:
            raise TypeError("fetcher must be a PinnedWebsiteHTTPFetcher")
        if retrieval_authorizer is not None and not callable(retrieval_authorizer):
            raise TypeError("retrieval_authorizer must be callable")
        self.evidence_repository = evidence_repository
        self.fetcher = fetcher or PinnedWebsiteHTTPFetcher()
        self.retrieval_authorizer = retrieval_authorizer


    def _require_retrieval_authorization(self, counterparty: CounterpartyProfile, authorization_context: object, authorizer=None) -> AuthorizedHTTPRetrieval:
        """Fail closed unless an explicitly injected D03 grant evaluator authorizes this fetch."""
        selected_authorizer = authorizer if authorizer is not None else self.retrieval_authorizer
        if selected_authorizer is None:
            raise WebsiteInspectionError(
                "D03 source-specific retrieval authorization is required before HTTP inspection"
            )
        if not callable(selected_authorizer):
            raise WebsiteInspectionError("D03 source-specific retrieval authorizer is invalid")
        try:
            authorization = selected_authorizer(counterparty, authorization_context)
        except Exception as exc:
            raise WebsiteInspectionError(
                f"D03 source-specific retrieval authorization could not be verified: {exc}"
            ) from exc
        if not isinstance(authorization, AuthorizedHTTPRetrieval):
            raise WebsiteInspectionError(
                "D03 authorizer must return typed, transport-enforceable HTTP authorization"
            )
        if not authorization.allows_url(counterparty.website_url):
            raise WebsiteInspectionError(
                "D03 authorized origin/path does not match the counterparty website URL"
            )
        if (
            authorization.scope.group_id != counterparty.scope.group_id
            or authorization.scope.company_id != counterparty.scope.company_id
            or authorization.scope.business_id != counterparty.scope.business_id
        ):
            raise WebsiteInspectionError("D03 authorization scope does not match the counterparty scope")
        return authorization

    async def inspect_with_provider(
        self, counterparty: CounterpartyProfile, registry: TIAProviderRegistry, *,
        provider_id: str, contract_version: str,
        broker: ToolBroker, context: AgentExecutionContext,
        required_capabilities: frozenset[str] = frozenset({"public_website_inspection"}),
        data_classification: str = "public",
        retrieval_authorizer=None,
    ) -> tuple[EvidenceItem, ...]:
        """Resolve and invoke a registered website provider exclusively through ToolBroker."""
        if not isinstance(counterparty, CounterpartyProfile):
            raise TypeError("counterparty must be a CounterpartyProfile")
        if not counterparty.website_url:
            raise WebsiteInspectionError("Counterparty has no registered website URL")
        if data_classification != "public":
            raise WebsiteInspectionError("Only public website-inspection inputs may be sent to providers")
        if not isinstance(context, AgentExecutionContext):
            raise TypeError("A Foundation-authorized AgentExecutionContext is required")
        required_export_constraints = {"provider.data_classification:public", "provider.external_transfer:approved"}
        if not required_export_constraints.issubset(set(context.task.constraints)):
            raise WebsiteInspectionError("Provider use requires task-approved public data classification and external-transfer constraints")
        if context.role.role_id != "tia.agent.website_intelligence":
            raise WebsiteInspectionError("Only the TIA website-intelligence role may inspect providers")
        task_scope = context.task.scope
        if (
            task_scope.group_id != counterparty.scope.group_id
            or task_scope.business_id != counterparty.scope.business_id
            or (counterparty.scope.company_id is not None and counterparty.scope.company_id != task_scope.company_id)
        ):
            raise WebsiteInspectionError("Task scope must exactly match the counterparty Business scope")
        # Persist evidence under the exact Foundation-authorized scope, including Company.
        counterparty = replace(counterparty, scope=task_scope)
        declared_url = context.task.input_payload.get("public_website_url")
        if declared_url != counterparty.website_url:
            raise WebsiteInspectionError("Task must explicitly approve this public website URL for provider inspection")
        declared_counterparty = context.task.input_payload.get("counterparty_id")
        if declared_counterparty is not None and declared_counterparty != counterparty.counterparty_id:
            raise WebsiteInspectionError("Task counterparty identity does not match the inspection target")
        retrieval_authorization = self._require_retrieval_authorization(counterparty, context, retrieval_authorizer)
        registration = registry.resolve(
            kind=ProviderKind.WEBSITE_INSPECTION, provider_id=provider_id,
            contract_version=contract_version, required_capabilities=required_capabilities,
            data_classification=data_classification,
        )
        tool_id = provider_tool_id(registration)
        suffix = hashlib.sha256(
            f"{provider_id}|{contract_version}|{counterparty.counterparty_id}|{counterparty.website_url}".encode()
        ).hexdigest()[:24]
        result = await broker.invoke(
            context, tool_id, serialize_website_url(counterparty.website_url, retrieval_authorization),
            idempotency_key=f"{context.task.idempotency_key}:website:{suffix}",
        )
        if result.tool_id != tool_id or result.output_contract != "TIA.WebsiteInspectionResult.v1":
            raise WebsiteInspectionError("Governed provider result does not match the selected tool contract")
        if result.payload.get("provider_id") != provider_id or result.payload.get("contract_version") != contract_version:
            raise WebsiteInspectionError("Provider identity/version does not match the selected registration")
        try:
            facts_raw = result.payload["facts"]
            if not isinstance(facts_raw, (list, tuple)):
                raise TypeError
            facts = tuple(ExtractedWebsiteFact(
                claim_key=item["claim_key"], observation=item["observation"],
                polarity=EvidencePolarity(item["polarity"]), context=item.get("context", ""),
            ) for item in facts_raw if isinstance(item, Mapping))
            if len(facts) != len(facts_raw):
                raise TypeError
            inspection = WebsiteInspectionResult(
                requested_url=result.payload["requested_url"],
                final_url=result.payload["final_url"],
                page_title=result.payload["page_title"],
                inspected_at=result.payload["inspected_at"],
                facts=facts,
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise WebsiteInspectionError("Governed provider returned invalid website evidence") from exc

        return self._persist_inspection(
            counterparty, inspection,
            evidence_id_namespace=f"{context.task.idempotency_key}:{provider_id}:{contract_version}:{counterparty.counterparty_id}:{counterparty.website_url}",
        )

    def inspect(
        self, counterparty: CounterpartyProfile, adapter: WebsiteInspectionAdapter | None = None,
        *, evidence_id_namespace: str | None = None, authorization_context: object = None, retrieval_authorizer=None,
    ) -> tuple[EvidenceItem, ...]:
        if not isinstance(counterparty, CounterpartyProfile):
            raise TypeError("counterparty must be a CounterpartyProfile")
        if not counterparty.website_url:
            raise WebsiteInspectionError("Counterparty has no registered website URL")
        retrieval_authorization = self._require_retrieval_authorization(
            counterparty, authorization_context, retrieval_authorizer,
        )
        adapter = adapter or BasicHTMLWebsiteInspectionAdapter()
        if callable(getattr(adapter, "inspect", None)) or not callable(
            getattr(adapter, "inspect_document", None)
        ):
            raise WebsiteInspectionError(
                "URL-fetching adapters are unsupported; a parser-only inspect_document adapter is required"
            )
        fetched = self.fetcher.fetch(
            counterparty.website_url, authorization=retrieval_authorization,
        )
        content = adapter.inspect_document(
            WebsitePageDocument(fetched.content_type, fetched.body)
        )
        if not isinstance(content, WebsiteInspectionContent):
            raise WebsiteInspectionError("Website parser returned invalid inspection content")
        result = WebsiteInspectionResult(
            requested_url=fetched.requested_url,
            final_url=fetched.final_url,
            page_title=content.page_title,
            inspected_at=content.inspected_at,
            facts=content.facts,
        )
        return self._persist_inspection(
            counterparty, result, evidence_id_namespace=evidence_id_namespace,
        )

    def _persist_inspection(
        self, counterparty: CounterpartyProfile, result: WebsiteInspectionResult,
        *, evidence_id_namespace: str | None = None,
    ) -> tuple[EvidenceItem, ...]:
        if result.requested_url != counterparty.website_url:
            raise WebsiteInspectionError("Inspection result does not match the requested website")
        evidence: list[EvidenceItem] = []
        for fact in result.facts:
            item = EvidenceItem(
                evidence_id=(
                    f"WEB-{hashlib.sha256((evidence_id_namespace + '|' + fact.claim_key + '|' + result.final_url + '|' + result.inspected_at).encode()).hexdigest()[:32]}"
                    if evidence_id_namespace is not None else f"WEB-{uuid4().hex}"
                ),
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
            try:
                self.evidence_repository.add_evidence(item)
            except EvidenceAlreadyExists:
                if evidence_id_namespace is None:
                    raise
                existing = self.evidence_repository.get_evidence(
                    item.evidence_id, business_id=counterparty.scope.business_id,
                )
                if existing != item:
                    raise WebsiteInspectionError("Idempotent evidence identity conflicts with stored content")
                item = existing
            evidence.append(item)
        return tuple(evidence)
