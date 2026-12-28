"""ToolBroker adapters for versioned TIA Discovery and Website providers.

Provider implementations remain synchronous domain ports. These wrappers
confine their invocation to the async ToolBroker boundary and serialize only
typed, scope-bound task inputs and provenance-bearing outputs.
"""
from __future__ import annotations

import asyncio
import hashlib
from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime, timezone
from typing import Mapping

from ai_group_platform.provider_execution import (
    GovernedProviderExecutor, ProviderAccountingFailed, ProviderOperationFailed, ProviderUsageReceipt,
)

from typing import TYPE_CHECKING

from tia.provider_registry import (
    ProviderKind, ProviderRegistration, TIAProviderRegistry,
)

if TYPE_CHECKING:
    from tia.companies.models import CounterpartyProfile
    from tia.requests.models import TradeRequest
    from tia.agents.tool_broker import ToolAdapter


class GovernedProviderAdapterError(RuntimeError):
    """A provider did not satisfy its registered typed contract."""


def provider_tool_id(registration: ProviderRegistration) -> str:
    return (
        f"tia.provider.{registration.contract.kind.value}:"
        f"{registration.provider_id}@{registration.contract.contract_version}"
    )


@dataclass(frozen=True, slots=True)
class ProviderUsageBinding:
    policy_id: str
    service_id: str
    reserved_units: int
    reserved_cost: Decimal
    currency: str

    def __post_init__(self) -> None:
        if not self.policy_id.strip() or not self.service_id.strip():
            raise ValueError("usage policy and service IDs are required")
        if isinstance(self.reserved_units, bool) or self.reserved_units < 1:
            raise ValueError("reserved_units must be a positive integer")
        cost = self.reserved_cost if isinstance(self.reserved_cost, Decimal) else Decimal(str(self.reserved_cost))
        if not cost.is_finite() or cost < 0:
            raise ValueError("reserved_cost must be finite and non-negative")
        if len(self.currency) != 3 or self.currency.upper() != self.currency:
            raise ValueError("currency must be a three-letter uppercase code")
        object.__setattr__(self, "reserved_cost", cost)


@dataclass(frozen=True, slots=True)
class ProviderAdapterResponse:
    result: object
    usage_receipt: ProviderUsageReceipt

    def __post_init__(self) -> None:
        if not isinstance(self.usage_receipt, ProviderUsageReceipt):
            raise TypeError("provider adapters must return a typed usage receipt")


def build_provider_tool_bindings(
    registry: TIAProviderRegistry,
    *,
    usage_executor: GovernedProviderExecutor,
    usage_bindings: Mapping[str, ProviderUsageBinding],
    usage_audit_sink,
    reconciliation_case_store=None,
    incident_projection_invoker=None,
    website_fetcher=None,
) -> tuple[tuple[ToolSpec, ...], Mapping[str, ToolAdapter]]:
    """Create immutable ToolBroker declarations for all registered providers.

    Registration does not imply readiness: ToolBroker may contain disabled or
    unready bindings, but execution services resolve readiness before invoking.
    """
    from tia.agents.tool_broker import ToolEffect, ToolSpec

    specs: list[ToolSpec] = []
    adapters: dict[str, ToolAdapter] = {}
    for registration in registry.list_registrations():
        tool_id = provider_tool_id(registration)
        if getattr(registration.adapter, "provider_id", None) != registration.provider_id:
            raise ValueError("Provider adapter identity does not match its registry provider_id")
        if getattr(registration.adapter, "contract_version", None) != registration.contract.contract_version:
            raise ValueError("Provider adapter contract version does not match its registry registration")
        if registration.contract.kind == ProviderKind.DISCOVERY:
            if not callable(getattr(registration.adapter, "discover", None)):
                raise ValueError("Discovery provider does not implement discover(request)")
            spec = ToolSpec(
                tool_id=tool_id,
                capability="approved_source.search",
                input_contract="TIA.DiscoveryRequest.v1",
                output_contract="TIA.CandidateSeedSet.v1",
                effect=ToolEffect.READ_ONLY,
            )
            binding = usage_bindings.get(registration.provider_id)
            if binding is None:
                raise ValueError("Every registered provider requires a Business-scoped usage binding")
            adapters[tool_id] = _DiscoveryToolAdapter(
                registration, spec, usage_executor, binding, usage_audit_sink,
                reconciliation_case_store=reconciliation_case_store,
                incident_projection_invoker=incident_projection_invoker,
            )
        elif registration.contract.kind == ProviderKind.WEBSITE_INSPECTION:
            if (
                callable(getattr(registration.adapter, "inspect", None))
                or not callable(getattr(registration.adapter, "inspect_document", None))
            ):
                raise ValueError(
                    "URL-fetching website providers are unsupported; external browser providers "
                    "are disabled pending a separately verified network-security contract"
                )
            spec = ToolSpec(
                tool_id=tool_id,
                capability="public_page.inspect",
                input_contract="TIA.WebsiteInspectionRequest.v1",
                output_contract="TIA.WebsiteInspectionResult.v1",
                effect=ToolEffect.READ_ONLY,
            )
            binding = usage_bindings.get(registration.provider_id)
            if binding is None:
                raise ValueError("Every registered provider requires a Business-scoped usage binding")
            adapters[tool_id] = _WebsiteInspectionToolAdapter(
                registration, spec, usage_executor, binding, usage_audit_sink,
                reconciliation_case_store=reconciliation_case_store,
                incident_projection_invoker=incident_projection_invoker,
                website_fetcher=website_fetcher,
            )
        else:
            raise ValueError("Unsupported TIA provider kind")
        specs.append(spec)
    return tuple(specs), adapters


@dataclass(frozen=True, slots=True)
class PublicDiscoveryProfile:
    """Minimal explicitly task-approved public search terms; no private request fields."""
    search_terms: str
    target_countries: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.search_terms, str) or not self.search_terms.strip() or len(self.search_terms) > 1000:
            raise ValueError("public search terms must be non-empty and bounded")
        if len(self.target_countries) > 50 or any(
            not isinstance(item, str) or not item.strip() or len(item) > 100
            for item in self.target_countries
        ):
            raise ValueError("public target countries must be bounded non-empty strings")


def _public_discovery_profile_from_payload(payload: Mapping[str, object]) -> PublicDiscoveryProfile:
    try:
        return PublicDiscoveryProfile(
            search_terms=payload["search_terms"],
            target_countries=tuple(payload["target_countries"]),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise GovernedProviderAdapterError("Payload does not match TIA.PublicDiscoveryProfile.v1") from exc


def serialize_public_discovery_profile(profile: PublicDiscoveryProfile) -> dict[str, object]:
    return {
        "search_terms": profile.search_terms,
        "target_countries": list(profile.target_countries),
    }


def _website_url_from_payload(payload: Mapping[str, object]) -> str:
    value = payload.get("website_url")
    if not isinstance(value, str) or not value.lower().startswith(("https://", "http://")) or len(value) > 2048:
        raise GovernedProviderAdapterError("Payload must contain one bounded public HTTP(S) website URL")
    return value


def serialize_website_url(url: str, authorization=None) -> dict[str, object]:
    from tia.research_integration.source_retrieval_contracts import AuthorizedHTTPRetrieval
    if not isinstance(authorization, AuthorizedHTTPRetrieval):
        raise GovernedProviderAdapterError(
            "Website inspection requires typed D03 transport authorization"
        )
    if not authorization.allows_url(url):
        raise GovernedProviderAdapterError("Website URL is outside the exact D03 grant")
    return {"website_url": url, "retrieval_authorization": authorization.to_payload()}


def _assert_provider_eligible(registration: ProviderRegistration, required_capability: str) -> None:
    if not registration.enabled or not registration.ready or registration.health != "healthy":
        raise GovernedProviderAdapterError("Provider is not enabled, ready and healthy")
    if not registration.conformance_passed:
        raise GovernedProviderAdapterError("Provider has not passed contract conformance")
    if required_capability not in registration.contract.capabilities:
        raise GovernedProviderAdapterError("Provider registration lacks the required capability")
    if "public" not in registration.contract.accepted_data_classifications:
        raise GovernedProviderAdapterError("Provider is not approved for public-only TIA inputs")
    if getattr(registration.adapter, "provider_id", None) != registration.provider_id:
        raise GovernedProviderAdapterError("Provider adapter identity does not match its registration")
    if getattr(registration.adapter, "contract_version", None) != registration.contract.contract_version:
        raise GovernedProviderAdapterError("Provider adapter contract version does not match its registration")


class _ProviderUsageAdapter:
    def __init__(
        self, registration, spec, usage_executor, usage_binding, usage_audit_sink,
        *, reconciliation_case_store=None, incident_projection_invoker=None,
    ):
        self.registration = registration
        self.spec = spec
        self.usage_executor = usage_executor
        self.usage_binding = usage_binding
        self.usage_audit_sink = usage_audit_sink
        self.reconciliation_case_store = reconciliation_case_store
        self.incident_projection_invoker = incident_projection_invoker

    def _usage_identity(self, scope, idempotency_key):
        if not scope.business_id:
            raise GovernedProviderAdapterError("Provider usage requires an exact Business scope")
        digest = hashlib.sha256(
            f"{scope.business_id}|{self.registration.provider_id}|{idempotency_key}".encode()
        ).hexdigest()
        return f"tia-usage:{self.registration.provider_id}:{digest}", f"tia-usage-reservation:{digest}"

    async def record_reconciliation_case(
        self, *, context, tool_ref, idempotency_key, payload_digest, error,
    ):
        """Persist a case only after ToolBroker commits outcome_unknown.

        Provider identity and usage binding come from this registered adapter;
        the task contributes only its authenticated execution context and
        invocation key. The SQLite store independently verifies both ledgers.
        """
        if not isinstance(error, (ProviderOperationFailed, ProviderAccountingFailed)):
            return
        if self.reconciliation_case_store is None:
            return
        _, expected_reservation_id = self._usage_identity(
            context.task.scope, idempotency_key,
        )
        if error.reservation_id != expected_reservation_id:
            raise GovernedProviderAdapterError(
                "Ambiguous provider exception does not match the registered usage reservation"
            )
        # A settlement/audit persistence error may occur after the provider
        # returned. Only create a usage-reconciliation case if the exact
        # reservation is still RESERVED; a committed SETTLED reservation is
        # accounted for by its transactional usage-audit outbox, not by a
        # second settlement workflow.
        guard = getattr(self.usage_executor, "_usage_guard", None)
        get_reservation = getattr(guard, "get_reservation", None)
        if callable(get_reservation):
            current = get_reservation(expected_reservation_id, business_id=context.task.scope.business_id)
            if current.status.value not in {"RESERVED", "RECONCILIATION_REQUIRED"}:
                return
        if current.status.value == "RECONCILIATION_REQUIRED":
            receipt = getattr(error, "receipt", None)
            if receipt is None:
                raise GovernedProviderAdapterError(
                    "Usage overrun has no typed provider receipt; case cannot be safely created"
                )
            usage_key, _ = self._usage_identity(context.task.scope, idempotency_key)
            if (
                receipt.provider_id != self.registration.provider_id
                or receipt.service_id != self.usage_binding.service_id
                or receipt.attempt_id != usage_key
                or receipt.currency != self.usage_binding.currency
                or current.actual_units != receipt.units
                or current.actual_cost != receipt.actual_cost
            ):
                raise GovernedProviderAdapterError(
                    "Typed receipt does not match the exact Business-scoped overrun reservation"
                )
            from tia.agents.usage_overrun import ProviderUsageOverrunCase
            case_digest = hashlib.sha256(
                f"{context.task.task_id}|{tool_ref}|{idempotency_key}|{receipt.provider_receipt_ref}".encode()
            ).hexdigest()
            evidence_digest = hashlib.sha256(
                f"{payload_digest}|{receipt.provider_id}|{receipt.service_id}|{receipt.attempt_id}|"
                f"{receipt.provider_request_id}|{receipt.provider_receipt_ref}|{receipt.units}|"
                f"{receipt.actual_cost}|{receipt.cost_basis}|{receipt.currency}".encode()
            ).hexdigest()
            overrun = ProviderUsageOverrunCase(
                case_id=f"tia-usage-overrun:{case_digest}",
                scope=context.task.scope, task_id=context.task.task_id,
                executor_role_id=context.role.role_id,
                provider_id=self.registration.provider_id,
                provider_contract_version=self.registration.contract.contract_version,
                service_id=self.usage_binding.service_id, tool_id=self.spec.tool_id,
                tool_contract_ref=tool_ref, invocation_idempotency_key=idempotency_key,
                payload_digest=payload_digest, reservation_id=expected_reservation_id,
                policy_id=self.usage_binding.policy_id,
                reserved_units=self.usage_binding.reserved_units,
                reserved_cost=self.usage_binding.reserved_cost,
                actual_units=receipt.units, actual_cost=receipt.actual_cost,
                currency=receipt.currency, provider_request_id=receipt.provider_request_id,
                provider_receipt_ref=receipt.provider_receipt_ref,
                evidence_digest=evidence_digest,
            )
            self.reconciliation_case_store.create_open(overrun)
            return
        if current.status.value != "RESERVED":
            return
        from tia.agents.reconciliation import ReconciliationCase
        case_digest = hashlib.sha256(
            f"{context.task.task_id}|{tool_ref}|{idempotency_key}".encode()
        ).hexdigest()
        policy = context.task.execution_policy
        if policy is None:
            if context.worker_identity_verified or context.worker_id is not None or context.attempt_id is not None:
                raise GovernedProviderAdapterError(
                    "Ungoverned task cannot attach worker-bound reconciliation provenance"
                )
            executor_worker_id = executor_attempt_id = None
        else:
            # Preserve the durable UNKNOWN case even if provenance is missing;
            # the recovery resolver and Foundation invoker will fail closed.
            identity_is_bound = (
                context.worker_identity_verified
                and isinstance(context.worker_id, str) and bool(context.worker_id.strip())
                and isinstance(context.attempt_id, str) and bool(context.attempt_id.strip())
                and context.worker_id in (
                    policy.primary_worker_id, *policy.allowed_alternate_worker_ids,
                )
                and context.role.role_id in policy.allowed_role_ids
            )
            executor_worker_id = context.worker_id if identity_is_bound else None
            executor_attempt_id = context.attempt_id if identity_is_bound else None
        case = ReconciliationCase(
            case_id=f"tia-reconciliation:{case_digest}",
            scope=context.task.scope,
            task_id=context.task.task_id,
            executor_role_id=context.role.role_id,
            provider_id=self.registration.provider_id,
            provider_contract_version=self.registration.contract.contract_version,
            service_id=self.usage_binding.service_id,
            tool_id=self.spec.tool_id,
            tool_contract_ref=tool_ref,
            invocation_idempotency_key=idempotency_key,
            usage_reservation_id=expected_reservation_id,
            usage_policy_id=self.usage_binding.policy_id,
            payload_digest=payload_digest,
            reserved_units=self.usage_binding.reserved_units,
            reserved_cost=self.usage_binding.reserved_cost,
            currency=self.usage_binding.currency,
            executor_worker_id=executor_worker_id,
            executor_attempt_id=executor_attempt_id,
        )
        self.reconciliation_case_store.create_open(case)
        if self.incident_projection_invoker is not None:
            self.incident_projection_invoker.project(context, case)

    async def _execute(self, operation, *, scope, actor_id, task_id, correlation_id, idempotency_key):
        binding = self.usage_binding
        usage_key, reservation_id = self._usage_identity(scope, idempotency_key)

        async def audit_usage(outcome, reservation, receipt=None):
            # Successful settlement has its own transactionally persisted
            # usage outbox event. Do not send it directly or create a second,
            # non-atomic Foundation event here.
            if outcome == "usage_settled":
                return
            metadata = (
                f"{reservation.reservation_id}|{reservation.policy_id}|{reservation.business_id}|"
                f"{reservation.units}|{reservation.reserved_cost}|{reservation.actual_units}|"
                f"{reservation.actual_cost}|{reservation.currency}|{reservation.status.value}|"
                f"{receipt.provider_request_id if receipt else ''}|"
                f"{receipt.provider_receipt_ref if receipt else ''}"
            )
            await self.usage_audit_sink.record_attempt(
                actor_id=actor_id, task_id=task_id, correlation_id=correlation_id,
                scope=scope,
                tool_id=f"tia.provider.usage:{self.registration.provider_id}@{binding.service_id}",
                idempotency_key=usage_key, approval_ref=None,
                payload_digest=hashlib.sha256(metadata.encode()).hexdigest(),
                outcome=outcome,
            )

        return await self.usage_executor.execute_async(
            policy_id=binding.policy_id, business_id=scope.business_id,
            provider_id=self.registration.provider_id, service_id=binding.service_id,
            idempotency_key=usage_key, units=binding.reserved_units,
            reserved_cost=binding.reserved_cost, currency=binding.currency,
            occurred_at=datetime.now(timezone.utc), reservation_id=reservation_id,
            operation=lambda: operation(usage_key),
            usage_receipt=lambda response: response.usage_receipt,
            usage_event=audit_usage,
            reservation_audit_event=lambda reservation_id: {
                "event_id":f"provider-usage-reserved:{reservation_id}","group_id":scope.group_id,"company_id":scope.company_id,
                "business_id":scope.business_id,"actor_id":actor_id,"task_id":task_id,"correlation_id":correlation_id,
                "provider_id":self.registration.provider_id,"service_id":binding.service_id,"tool_id":self.spec.tool_id,
                "idempotency_key":usage_key,"payload_digest":hashlib.sha256(f"{task_id}|{self.spec.tool_id}|{usage_key}".encode()).hexdigest(),
                "currency":binding.currency,
            },
            pre_invocation_release_audit_event=lambda reservation: {
                "event_id":f"provider-usage-not-invoked:{reservation.reservation_id}","group_id":scope.group_id,"company_id":scope.company_id,
                "business_id":scope.business_id,"actor_id":actor_id,"task_id":task_id,"correlation_id":correlation_id,
                "provider_id":self.registration.provider_id,"service_id":binding.service_id,"tool_id":self.spec.tool_id,
                "idempotency_key":reservation.idempotency_key,"payload_digest":hashlib.sha256(f"{task_id}|{self.spec.tool_id}|{reservation.idempotency_key}".encode()).hexdigest(),
                "currency":reservation.currency,
            },
            settlement_audit_event=lambda reservation, receipt: {
                "event_id": f"provider-usage-settled:{reservation.reservation_id}",
                "group_id": scope.group_id,
                "company_id": scope.company_id,
                "business_id": scope.business_id,
                "actor_id": actor_id,
                "task_id": task_id,
                "correlation_id": correlation_id,
                "provider_id": receipt.provider_id,
                "service_id": receipt.service_id,
                "tool_id": f"tia.provider.usage:{self.registration.provider_id}@{binding.service_id}",
                "idempotency_key": reservation.idempotency_key,
                "payload_digest": hashlib.sha256(
                    (
                        f"{reservation.reservation_id}|{receipt.provider_request_id}|"
                        f"{receipt.provider_receipt_ref}|{receipt.units}|"
                        f"{receipt.actual_cost}|{receipt.cost_basis}|{receipt.currency}"
                    ).encode()
                ).hexdigest(),
                "provider_request_id": receipt.provider_request_id,
                "provider_receipt_ref": receipt.provider_receipt_ref,
                "cost_basis": receipt.cost_basis,
                "currency": receipt.currency,
                "outcome": "usage_settled",
            },
        )


class _DiscoveryToolAdapter(_ProviderUsageAdapter):
    async def invoke(self, payload, *, scope, correlation_id, idempotency_key, actor_id, task_id):
        from tia.agents.tool_broker import ToolCallResult
        from tia.discovery.models import CandidateSeed
        _assert_provider_eligible(self.registration, "company_search")
        profile = _public_discovery_profile_from_payload(payload)
        execution = await self._execute(
            lambda attempt_key: asyncio.to_thread(
                self.registration.adapter.discover, profile, idempotency_key=attempt_key,
            ),
            scope=scope, actor_id=actor_id, task_id=task_id,
            correlation_id=correlation_id, idempotency_key=idempotency_key,
        )
        response = execution.result
        if not isinstance(response, ProviderAdapterResponse):
            raise GovernedProviderAdapterError("Discovery provider must return ProviderAdapterResponse with usage receipt")
        seeds = tuple(response.result)
        if any(not isinstance(seed, CandidateSeed) for seed in seeds):
            raise GovernedProviderAdapterError("Discovery provider returned a non-CandidateSeed result")
        return ToolCallResult(
            tool_id=self.spec.tool_id, output_contract=self.spec.output_contract,
            payload={
                "provider_id": self.registration.provider_id,
                "contract_version": self.registration.contract.contract_version,
                "seeds": [{
                    "legal_name": seed.legal_name, "country": seed.country,
                    "roles": [role.value for role in seed.roles],
                    "source_url": seed.source_url, "source_name": seed.source_name,
                    "discovered_at": seed.discovered_at, "website_url": seed.website_url,
                } for seed in seeds],
            },
        )


class _WebsiteInspectionToolAdapter(_ProviderUsageAdapter):
    def __init__(self, *args, website_fetcher=None, **kwargs):
        super().__init__(*args, **kwargs)
        from tia.website_intelligence.pinned_http import PinnedWebsiteHTTPFetcher
        if website_fetcher is not None and type(website_fetcher) is not PinnedWebsiteHTTPFetcher:
            raise TypeError("website_fetcher must be a PinnedWebsiteHTTPFetcher")
        self.website_fetcher = website_fetcher or PinnedWebsiteHTTPFetcher()

    async def invoke(self, payload, *, scope, correlation_id, idempotency_key, actor_id, task_id):
        from tia.website_intelligence.models import (
            WebsiteInspectionContent, WebsiteInspectionResult, WebsitePageDocument,
        )
        from tia.agents.tool_broker import ToolCallResult
        _assert_provider_eligible(self.registration, "public_website_inspection")
        website_url = _website_url_from_payload(payload)
        from tia.research_integration.source_retrieval_contracts import AuthorizedHTTPRetrieval
        try:
            retrieval_authorization = AuthorizedHTTPRetrieval.from_payload(
                payload.get("retrieval_authorization")
            )
        except (TypeError, ValueError, KeyError) as exc:
            raise GovernedProviderAdapterError(
                "ToolBroker payload lacks valid typed D03 transport authorization"
            ) from exc
        if (
            retrieval_authorization.scope.group_id != scope.group_id
            or retrieval_authorization.scope.company_id != scope.company_id
            or retrieval_authorization.scope.business_id != scope.business_id
        ):
            raise GovernedProviderAdapterError("D03 authorization scope does not match the provider task scope")

        fetched = await asyncio.to_thread(
            self.website_fetcher.fetch, website_url, authorization=retrieval_authorization,
        )
        document = WebsitePageDocument(fetched.content_type, fetched.body)
        execution = await self._execute(
            lambda attempt_key: asyncio.to_thread(
                self.registration.adapter.inspect_document, document,
                idempotency_key=attempt_key,
            ),
            scope=scope, actor_id=actor_id, task_id=task_id,
            correlation_id=correlation_id, idempotency_key=idempotency_key,
        )
        response = execution.result
        if not isinstance(response, ProviderAdapterResponse):
            raise GovernedProviderAdapterError(
                "Website parser must return ProviderAdapterResponse with usage receipt"
            )
        content = response.result
        if not isinstance(content, WebsiteInspectionContent):
            raise GovernedProviderAdapterError("Website parser returned invalid inspection content")
        result = WebsiteInspectionResult(
            requested_url=fetched.requested_url,
            final_url=fetched.final_url,
            page_title=content.page_title,
            inspected_at=content.inspected_at,
            facts=content.facts,
        )
        return ToolCallResult(
            tool_id=self.spec.tool_id, output_contract=self.spec.output_contract,
            payload={
                "provider_id": self.registration.provider_id,
                "contract_version": self.registration.contract.contract_version,
                "requested_url": result.requested_url, "final_url": result.final_url,
                "page_title": result.page_title, "inspected_at": result.inspected_at,
                "facts": [{
                    "claim_key": fact.claim_key, "observation": fact.observation,
                    "polarity": fact.polarity.value, "context": fact.context,
                } for fact in result.facts],
            },
        )
