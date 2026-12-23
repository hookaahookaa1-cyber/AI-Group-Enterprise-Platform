"""Provider-neutral structured model runtime for TIA role execution.

No vendor SDK is imported here. Concrete adapters are injected and cannot
receive unrestricted tool handles through this interface.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Mapping, Protocol

from group_foundation.models import Scope

from .catalog import TIA_ROLE_CATALOG
from .contracts import AgentTaskResult, AgentTaskStatus
from .execution import AgentExecutionContext, AgentExecutor
from .model_routing import DataClassification


class ModelRuntimeError(RuntimeError):
    """Raised when a provider response or structured output is unusable."""


@dataclass(frozen=True, slots=True)
class AgentPromptSpec:
    role_id: str
    version: str
    system_instruction: str
    input_contracts: tuple[str, ...]
    output_contracts: tuple[str, ...]
    max_output_tokens: int = 2048
    data_classification: DataClassification = DataClassification.BUSINESS_CONFIDENTIAL

    def __post_init__(self) -> None:
        if self.role_id not in {role.role_id for role in TIA_ROLE_CATALOG.list_roles()}:
            raise ValueError("Prompt role is not registered in the TIA role catalogue")
        if not self.version.strip() or not self.system_instruction.strip():
            raise ValueError("Prompt version and system instruction are required")
        if not isinstance(self.data_classification, DataClassification):
            raise ValueError("Prompt data_classification must be a DataClassification")
        role = TIA_ROLE_CATALOG.get_role(self.role_id)
        if not set(self.input_contracts).issubset(role.input_contracts):
            raise ValueError("Prompt input contracts exceed the role contract")
        if not set(self.output_contracts).issubset(role.output_contracts):
            raise ValueError("Prompt output contracts exceed the role contract")
        if not self.input_contracts or not self.output_contracts:
            raise ValueError("Prompt must declare input and output contracts")
        if isinstance(self.max_output_tokens, bool) or not 128 <= self.max_output_tokens <= 16384:
            raise ValueError("max_output_tokens must be between 128 and 16384")


class PromptRegistry:
    def __init__(self, specs: tuple[AgentPromptSpec, ...]):
        mapping = {spec.role_id: spec for spec in specs}
        if len(mapping) != len(specs):
            raise ValueError("Only one active prompt version per role is supported in this registry")
        self._specs = MappingProxyType(mapping)

    def get(self, role_id: str) -> AgentPromptSpec:
        try:
            return self._specs[role_id]
        except KeyError as exc:
            raise ModelRuntimeError("No active prompt is registered for this role") from exc

    def list_specs(self) -> tuple[AgentPromptSpec, ...]:
        return tuple(self._specs[key] for key in sorted(self._specs))


@dataclass(frozen=True, slots=True)
class ModelExecutionTargetBinding:
    target_id: str
    provider_id: str
    model_id: str
    contract_version: str
    capabilities: tuple[str, ...]
    configuration_identity: str
    provider_account_id: str | None = None
    provider_project_id: str | None = None
    quota_scope_id: str | None = None
    api_surface: str | None = None
    secret_reference_id: str | None = None
    requesting_business_id: str | None = None

    def __post_init__(self) -> None:
        for name in ("target_id", "provider_id", "model_id", "contract_version", "configuration_identity"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        provider_identity = (
            self.provider_account_id, self.provider_project_id, self.quota_scope_id,
            self.api_surface, self.secret_reference_id,
        )
        if any(value is not None for value in provider_identity):
            names = (
                "provider_account_id", "provider_project_id", "quota_scope_id",
                "api_surface", "secret_reference_id",
            )
            for name, value in zip(names, provider_identity):
                if value is not None and (
                    not isinstance(value, str) or not value.strip() or len(value) > 160
                ):
                    raise ValueError(f"{name} must be non-empty text <=160 characters when provided")
            if not all((self.quota_scope_id, self.api_surface, self.secret_reference_id)):
                raise ValueError("quota_scope_id, api_surface and secret_reference_id are required together")
        if self.requesting_business_id is not None and (
            not isinstance(self.requesting_business_id, str)
            or not self.requesting_business_id.strip()
            or len(self.requesting_business_id) > 160
        ):
            raise ValueError("requesting_business_id must be non-empty text <=160 characters when provided")
        capabilities = tuple(self.capabilities)
        if not capabilities or any(not isinstance(item, str) or not item.strip() for item in capabilities):
            raise ValueError("execution target capabilities must be explicit")
        if len(set(capabilities)) != len(capabilities):
            raise ValueError("execution target capabilities must be unique")
        object.__setattr__(self, "capabilities", capabilities)


@dataclass(frozen=True, slots=True)
class ModelRequest:
    task_id: str
    role_id: str
    correlation_id: str
    system_instruction: str
    input_contract: str
    input_payload: Mapping[str, object]
    constraints: tuple[str, ...]
    output_contract: str
    max_output_tokens: int
    deadline_at: datetime
    target_binding: ModelExecutionTargetBinding | None = None
    attempt_id: str | None = None
    idempotency_key: str | None = None
    data_classification: DataClassification = DataClassification.BUSINESS_CONFIDENTIAL

    def __post_init__(self) -> None:
        if not isinstance(self.data_classification, DataClassification):
            raise ValueError("Model request data_classification must be a DataClassification")
        if not all((self.task_id, self.role_id, self.correlation_id, self.system_instruction, self.input_contract, self.output_contract)):
            raise ValueError("Model request identifiers and contracts are required")
        if self.max_output_tokens < 128 or self.max_output_tokens > 16384:
            raise ValueError("Model request token limit is outside the approved bound")
        if self.deadline_at.tzinfo is None or self.deadline_at.utcoffset() is None:
            raise ValueError("Model request deadline must be timezone-aware")
        if self.attempt_id is not None and not self.attempt_id.strip():
            raise ValueError("attempt_id must be non-empty when provided")
        if self.idempotency_key is not None and not self.idempotency_key.strip():
            raise ValueError("idempotency_key must be non-empty when provided")
        copied = dict(self.input_payload)
        json.dumps(copied, allow_nan=False)
        object.__setattr__(self, "input_payload", MappingProxyType(copied))
        object.__setattr__(self, "constraints", tuple(self.constraints))


@dataclass(frozen=True, slots=True)
class ModelUsageReceipt:
    """Typed adapter-reported usage evidence; not an authenticity attestation.

    This record is diagnostic/transport data only. It MUST NOT authorize spend
    settlement until a provider-specific signature or attestation verifier is
    implemented and bound to the exact execution attempt (Issue #455).
    """

    provider_id: str
    model_id: str
    provider_request_id: str
    input_tokens: int
    output_tokens: int
    actual_cost: str
    currency: str
    receipt_reference: str
    issued_at: datetime

    def __post_init__(self) -> None:
        for name in ("provider_id", "model_id", "provider_request_id", "currency", "receipt_reference"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("input_tokens", "output_tokens"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if len(self.currency) != 3 or self.currency.upper() != self.currency:
            raise ValueError("currency must be a three-letter uppercase code")
        if not isinstance(self.actual_cost, str) or not self.actual_cost.strip():
            raise ValueError("actual_cost must be a decimal string")
        try:
            from decimal import Decimal
            cost = Decimal(self.actual_cost)
        except Exception as exc:
            raise ValueError("actual_cost must be a valid decimal string") from exc
        if not cost.is_finite() or cost < 0:
            raise ValueError("actual_cost must be finite and non-negative")
        if not isinstance(self.issued_at, datetime) or self.issued_at.tzinfo is None or self.issued_at.utcoffset() is None:
            raise ValueError("issued_at must be timezone-aware")
        object.__setattr__(self, "issued_at", self.issued_at.astimezone(timezone.utc))


@dataclass(frozen=True, slots=True)
class ModelResponse:
    provider_id: str
    model_id: str
    finish_reason: str
    output_payload: Mapping[str, object]
    input_tokens: int
    output_tokens: int
    latency_ms: int
    usage_metadata: Mapping[str, object]
    warnings: tuple[str, ...] = ()
    usage_receipt: ModelUsageReceipt | None = None

    def __post_init__(self) -> None:
        if not self.provider_id.strip() or not self.model_id.strip() or not self.finish_reason.strip():
            raise ValueError("Model response provider, model and finish reason are required")
        for name, value in (("input_tokens", self.input_tokens), ("output_tokens", self.output_tokens), ("latency_ms", self.latency_ms)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        usage = dict(self.usage_metadata)
        if self.usage_receipt is not None:
            if not isinstance(self.usage_receipt, ModelUsageReceipt):
                raise ValueError("usage_receipt must be a ModelUsageReceipt")
            receipt = self.usage_receipt
            if receipt.provider_id != self.provider_id or receipt.model_id != self.model_id:
                raise ValueError("usage receipt provider/model identity must match the model response")
            if receipt.input_tokens != self.input_tokens or receipt.output_tokens != self.output_tokens:
                raise ValueError("usage receipt token counts must match the model response")
            if usage.get("provider_request_id") != receipt.provider_request_id:
                raise ValueError("usage receipt request identity must match usage_metadata.provider_request_id")
        output = dict(self.output_payload)
        json.dumps(output, allow_nan=False)
        json.dumps(usage, allow_nan=False)
        object.__setattr__(self, "output_payload", MappingProxyType(output))
        if any(not isinstance(item, str) or not item.strip() for item in self.warnings):
            raise ValueError("Model warnings must be non-empty strings")
        object.__setattr__(self, "usage_metadata", MappingProxyType(usage))
        object.__setattr__(self, "warnings", tuple(self.warnings))


@dataclass(frozen=True, slots=True)
class ModelCancellationAcknowledgement:
    cancellation_acknowledged: bool
    confirmed_not_executed: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.cancellation_acknowledged, bool) or not isinstance(self.confirmed_not_executed, bool):
            raise ValueError("cancellation acknowledgement fields must be boolean")
        if self.confirmed_not_executed and not self.cancellation_acknowledged:
            raise ValueError("non-execution cannot be confirmed without cancellation acknowledgement")


@dataclass(frozen=True, slots=True)
class ValidatedAgentOutput:
    payload: Mapping[str, object]
    evidence_ids: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        copied = dict(self.payload)
        json.dumps(copied, allow_nan=False)
        if any(not isinstance(item, str) or not item.strip() for item in (*self.evidence_ids, *self.warnings)):
            raise ValueError("Evidence IDs and warnings must be non-empty strings")
        object.__setattr__(self, "payload", MappingProxyType(copied))
        object.__setattr__(self, "evidence_ids", tuple(self.evidence_ids))
        object.__setattr__(self, "warnings", tuple(self.warnings))


class ModelAdapter(Protocol):
    async def assert_target(self, binding: ModelExecutionTargetBinding) -> bool:
        """Accept or reject the exact configured execution target before generation."""
        ...

    async def generate(
        self, request: ModelRequest, *, execution_context: AgentExecutionContext,
    ) -> ModelResponse:
        """Return one structured response within request.deadline_at; do not detach work.

        The separately supplied trusted context permits adapter-side JIT secret
        resolution. It must never be copied into ModelRequest or model payloads.
        """
        ...

    async def cancel(self, attempt_id: str) -> ModelCancellationAcknowledgement:
        """Acknowledge bounded cancellation and whether execution is confirmed absent."""
        ...


class StructuredOutputValidator(Protocol):
    def validate(
        self,
        output_contract: str,
        payload: Mapping[str, object],
        *,
        scope: Scope,
    ) -> ValidatedAgentOutput:
        """Validate schema, field semantics and evidence references for this scope."""
        ...


class TaskClassificationResolver(Protocol):
    """Resolve classification from trusted intake/evidence records, not caller labels."""

    def resolve(self, task: object) -> DataClassification:
        """Return the authoritative class for the exact task and its attached data."""


class FailClosedTaskClassificationResolver:
    """Default until a trusted, evidence-backed classification service is composed."""

    def resolve(self, task: object) -> DataClassification:
        return DataClassification.BUSINESS_CONFIDENTIAL


def resolve_effective_data_classification(
    task: object,
    prompt: AgentPromptSpec,
    resolver: TaskClassificationResolver | None = None,
    *,
    execution_context: AgentExecutionContext | None = None,
) -> DataClassification:
    """Resolve the most restrictive task/prompt/authoritative class before routing."""
    classification_resolver = resolver or FailClosedTaskClassificationResolver()
    try:
        resolve_for_execution = getattr(classification_resolver, "resolve_for_execution", None)
        if execution_context is not None and callable(resolve_for_execution):
            authoritative = resolve_for_execution(execution_context)
        else:
            authoritative = classification_resolver.resolve(task)
    except Exception as exc:
        raise ModelRuntimeError("Trusted task classification could not be resolved") from exc
    if not isinstance(authoritative, DataClassification):
        raise ModelRuntimeError("Trusted task classification resolver returned an invalid classification")
    if not isinstance(getattr(task, "data_classification", None), DataClassification):
        raise ModelRuntimeError("Task classification is missing or invalid")
    rank = {
        DataClassification.PUBLIC: 0,
        DataClassification.INTERNAL: 1,
        DataClassification.BUSINESS_CONFIDENTIAL: 2,
        DataClassification.RESTRICTED: 3,
    }
    return max(
        (task.data_classification, prompt.data_classification, authoritative),
        key=rank.__getitem__,
    )


class LLMRoleExecutor(AgentExecutor):
    """Execute one role through an injected model adapter and strict validator."""

    def __init__(
        self, adapter: ModelAdapter, validator: StructuredOutputValidator, prompts: PromptRegistry,
        classification_resolver: TaskClassificationResolver | None = None,
    ):
        self.adapter = adapter
        self.validator = validator
        self.prompts = prompts
        self.classification_resolver = classification_resolver or FailClosedTaskClassificationResolver()

    async def run(
        self, context: AgentExecutionContext, *,
        effective_data_classification: DataClassification | None = None,
    ) -> AgentTaskResult:
        task = context.task
        prompt = self.prompts.get(context.role.role_id)
        if task.input_contract not in prompt.input_contracts:
            raise ModelRuntimeError("Task input contract is not supported by the active prompt")
        if task.expected_output_contract not in prompt.output_contracts:
            raise ModelRuntimeError("Task output contract is not supported by the active prompt")
        started = datetime.now(timezone.utc)
        # Resolve once before model routing. The routed executor supplies this
        # value so the selected target and actual provider request share one class.
        effective_classification = (
            effective_data_classification
            if effective_data_classification is not None
            else resolve_effective_data_classification(
                task, prompt, self.classification_resolver,
                execution_context=context,
            )
        )
        if not isinstance(effective_classification, DataClassification):
            raise ModelRuntimeError("Effective model data classification is invalid")
        floor_rank = {
            DataClassification.PUBLIC: 0,
            DataClassification.INTERNAL: 1,
            DataClassification.BUSINESS_CONFIDENTIAL: 2,
            DataClassification.RESTRICTED: 3,
        }
        minimum_classification = max(
            (task.data_classification, prompt.data_classification),
            key=floor_rank.__getitem__,
        )
        if floor_rank[effective_classification] < floor_rank[minimum_classification]:
            raise ModelRuntimeError("Effective classification cannot lower task or prompt sensitivity")
        request = ModelRequest(
            task_id=task.task_id,
            role_id=task.role_id,
            correlation_id=task.correlation_id,
            system_instruction=prompt.system_instruction,
            input_contract=task.input_contract,
            input_payload=task.input_payload,
            constraints=task.constraints,
            output_contract=task.expected_output_contract,
            max_output_tokens=prompt.max_output_tokens,
            deadline_at=task.deadline_at,
            data_classification=effective_classification,
        )
        response = await self.adapter.generate(request, execution_context=context)
        if not isinstance(response, ModelResponse):
            raise ModelRuntimeError("Model adapter returned an invalid response record")
        if response.finish_reason not in {"stop", "completed"}:
            raise ModelRuntimeError("Model response is incomplete or was stopped before structured output completion")
        validated = self.validator.validate(
            task.expected_output_contract,
            response.output_payload,
            scope=task.scope,
        )
        if not isinstance(validated, ValidatedAgentOutput):
            raise ModelRuntimeError("Structured output validator returned an invalid result")
        finished = datetime.now(timezone.utc)
        return AgentTaskResult(
            task_id=task.task_id,
            role_id=task.role_id,
            scope=task.scope,
            correlation_id=task.correlation_id,
            status=AgentTaskStatus.SUCCEEDED,
            output_contract=task.expected_output_contract,
            output_payload=validated.payload,
            evidence_ids=validated.evidence_ids,
            warnings=response.warnings + validated.warnings,
            started_at=started,
            finished_at=finished,
            usage_metadata={
                "provider_id": response.provider_id,
                "model_id": response.model_id,
                "input_tokens": response.input_tokens,
                "output_tokens": response.output_tokens,
                "latency_ms": response.latency_ms,
                "finish_reason": response.finish_reason,
                "provider_usage": dict(response.usage_metadata),
                "usage_receipt_trust": "unverified_adapter_reported_diagnostic_only",
                "usage_receipt": (
                    {
                        "provider_id": response.usage_receipt.provider_id,
                        "model_id": response.usage_receipt.model_id,
                        "provider_request_id": response.usage_receipt.provider_request_id,
                        "input_tokens": response.usage_receipt.input_tokens,
                        "output_tokens": response.usage_receipt.output_tokens,
                        "actual_cost": response.usage_receipt.actual_cost,
                        "currency": response.usage_receipt.currency,
                        "receipt_reference": response.usage_receipt.receipt_reference,
                        "issued_at": response.usage_receipt.issued_at.isoformat(),
                    }
                    if response.usage_receipt is not None else None
                ),
            },
        )


DEFAULT_PROMPTS = PromptRegistry((
    AgentPromptSpec(
        "tia.agent.orchestrator", "1.0.0",
        "Coordinate only the approved workflow. Decompose tasks, preserve exact Business scope, validate dependencies, and stop at approval gates. Never fabricate approvals, bypass verification, authorize spending, or make commercial commitments.",
        ("TradeRequest", "WorkflowState", "TaskResult"),
        ("TaskPlan", "WorkflowStatus", "EscalationRecord"),
    ),
    AgentPromptSpec(
        "tia.agent.request_manager", "1.0.0",
        "Normalize the trade request without changing its commercial meaning. Distinguish supplied facts, normalized values, assumptions, missing fields and questions. Never invent specifications, quantities, prices or delivery terms.",
        ("TradeInquiry", "ExistingTradeRequest"),
        ("NormalizedTradeRequest", "CompletenessReport", "ClarificationQuestions"),
    ),
    AgentPromptSpec(
        "tia.agent.discovery", "1.0.0",
        "Find relevant candidate counterparties only from supplied approved-source results. Preserve provenance and uncertainty. A search snippet is not verification. Never fabricate companies, websites, contacts, capacity or certifications.",
        ("DiscoveryProfile", "ApprovedSourcePolicy", "CounterpartyIndex"),
        ("SourcedCandidateSet", "MatchRationale", "ResearchLimitations"),
    ),
    AgentPromptSpec(
        "tia.agent.website_intelligence", "1.0.0",
        "Extract only statements supported by supplied public-page observations. Separate company self-claims from corroborated facts. Preserve page/source references and identify missing or contradictory evidence. Never infer legal identity, factory ownership or export eligibility from a website alone.",
        ("CounterpartyRecord", "ApprovedRetrievalPolicy"),
        ("WebsiteObservationSet", "EvidenceReferences", "RetrievalLimitations"),
    ),
    AgentPromptSpec(
        "tia.agent.verification", "1.0.0",
        "Assess each criterion separately against the supplied evidence. Explain source authority, entity match, freshness, support, contradiction and unknowns. Never issue unsupported legal, sanctions or regulatory clearance and never convert insufficient evidence into a pass.",
        ("CounterpartyRecord", "VerificationCriteria", "EvidenceSet"),
        ("CriterionAssessmentSet", "RiskFlags", "UnresolvedChecks"),
    ),
    AgentPromptSpec(
        "tia.agent.outreach", "1.0.0",
        "Prepare factual commercial drafts from approved request data only. Do not send messages, negotiate, accept offers, promise volumes, agree prices, sign or pay. Mark unknown terms and prepare an approval-ready draft for human review.",
        ("ApprovedTradeRequest", "SelectedCounterparty", "PublishedContactChannel"),
        ("RFQDraft", "ApprovalRequest", "StructuredOfferIntake", "FollowUpDraft"),
    ),
    AgentPromptSpec(
        "tia.agent.commercial_analyst", "1.0.0",
        "Compare only genuine supplied offers. Show original terms, normalized values, sources, assumptions and missing cost inputs. Do not invent prices, freight, duties, exchange rates, capacity or revenue. Produce decision support, never offer acceptance or a binding commitment.",
        ("TradeRequest", "SupplierOfferSet", "SourcedCostInputs", "VerificationSummary"),
        ("OfferComparison", "CostBuildUp", "MarginScenarios", "OpportunityReport"),
    ),
))

# Explicit public-only discovery prompt pack for the bounded Gemini Free MVP lane.
# The task's trusted classification resolver remains mandatory; this prompt alone
# never authorizes a lower-sensitivity route.
PUBLIC_RESEARCH_PROMPTS = PromptRegistry((
    AgentPromptSpec(
        "tia.agent.discovery", "1.0.0-public",
        "Research only information intentionally published for unrestricted public use. "
        "Use only supplied approved public-source observations. Do not accept or repeat "
        "buyer/supplier private context, personal contact details, quotations, prices, "
        "negotiation terms, confidential specifications, private annotations or credentials. "
        "Preserve source provenance and uncertainty; a search snippet is not verification. "
        "If supplied content appears mixed, sensitive or non-public, stop and report that "
        "the task requires the protected processing lane.",
        ("DiscoveryProfile", "ApprovedSourcePolicy", "CounterpartyIndex"),
        ("SourcedCandidateSet", "MatchRationale", "ResearchLimitations"),
        data_classification=DataClassification.PUBLIC,
    ),
))

