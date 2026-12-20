"""Planning-only buyer research decomposition for capability-led intake.

This module prepares a deterministic, non-runnable research brief from an
explicit WP-3 signal and WP-1 product identity. It does not discover buyers,
select sources, establish demand, authorize outreach, or create a D07 record.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
import json

from group_foundation.models import Scope
from tia.intake.models import HypothesisKind, SignalHypothesis, TIAIntakeSignal
from tia.products.models import ProductServiceIdentity, ProductServiceLifecycleState


class BuyerResearchLayer(StrEnum):
    BUYER_SEGMENT_DISCOVERY = "buyer_segment_discovery"
    BUYER_ORGANIZATION_DISCOVERY = "buyer_organization_discovery"
    BUYER_NEED_EVIDENCE_REVIEW = "buyer_need_evidence_review"
    BUYER_QUALIFICATION_REVIEW = "buyer_qualification_review"


@dataclass(frozen=True, slots=True)
class BuyerResearchTaskDraft:
    """One deterministic draft task; it can never be dispatched or executed."""

    task_id: str
    layer: BuyerResearchLayer
    signal_id: str
    product_service_id: str
    product_name: str
    buyer_market_country: str
    hypothesis_ids: tuple[str, ...]
    depends_on: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    execution_enabled: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or len(self.task_id) != 64:
            raise ValueError("task_id must be a SHA-256 hex digest")
        try:
            int(self.task_id, 16)
        except ValueError as exc:
            raise ValueError("task_id must be a SHA-256 hex digest") from exc
        if not isinstance(self.layer, BuyerResearchLayer):
            raise ValueError("layer must be a BuyerResearchLayer")
        for name in ("signal_id", "product_service_id", "product_name", "buyer_market_country"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("hypothesis_ids", "depends_on", "source_ids"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{name} must be a tuple of non-empty strings")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} must not contain duplicates")
        if self.source_ids:
            raise ValueError("planning-only buyer research cannot select source IDs")
        if self.execution_enabled:
            raise ValueError("planning-only buyer research cannot enable execution")


@dataclass(frozen=True, slots=True)
class IntakeBuyerResearchPlanDraft:
    """Immutable buyer-research plan tied to one exact signal and product version."""

    signal_id: str
    signal_version: int
    scope: Scope
    product_service_id: str
    product_name: str
    buyer_market_countries: tuple[str, ...]
    hypotheses: tuple[SignalHypothesis, ...]
    tasks: tuple[BuyerResearchTaskDraft, ...]
    blocking_gaps: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("signal_id", "product_service_id", "product_name"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.signal_version, bool) or not isinstance(self.signal_version, int) or self.signal_version < 1:
            raise ValueError("signal_version must be positive")
        if not isinstance(self.scope, Scope) or not self.scope.group_id or not self.scope.business_id:
            raise ValueError("exact Group and Business scope is required")
        if not isinstance(self.buyer_market_countries, tuple):
            raise ValueError("buyer_market_countries must be a tuple")
        if any(not isinstance(country, str) or not country.strip() for country in self.buyer_market_countries):
            raise ValueError("buyer market countries must be explicit non-empty strings")
        if len(set(self.buyer_market_countries)) != len(self.buyer_market_countries):
            raise ValueError("buyer market country selectors must be unique")
        if not isinstance(self.hypotheses, tuple) or any(
            not isinstance(item, SignalHypothesis) for item in self.hypotheses
        ):
            raise ValueError("hypotheses must be an immutable tuple of SignalHypothesis values")
        if not isinstance(self.tasks, tuple) or any(
            not isinstance(item, BuyerResearchTaskDraft) for item in self.tasks
        ):
            raise ValueError("tasks must be an immutable tuple of BuyerResearchTaskDraft values")
        if not isinstance(self.blocking_gaps, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.blocking_gaps
        ):
            raise ValueError("blocking_gaps must contain non-empty strings")
        required_gaps = {
            "D03_SOURCE_COVERAGE_NOT_RESOLVED_SOURCE_SELECTION_DISABLED",
            "PLANNING_ONLY_NO_EXTERNAL_RESEARCH_OR_OUTREACH_AUTHORIZED",
        }
        if not required_gaps.issubset(set(self.blocking_gaps)):
            raise ValueError("buyer research plans must remain blocked by D03 coverage and execution authorization")
        if not self.buyer_market_countries and "NO_EXPLICIT_BUYER_MARKET_COUNTRY_SELECTOR" not in self.blocking_gaps:
            raise ValueError("a plan without explicit buyer markets must state the missing selector")
        expected = {
            (country, layer)
            for country in self.buyer_market_countries
            for layer in BuyerResearchLayer
        }
        actual = tuple((task.buyer_market_country, task.layer) for task in self.tasks)
        if len(set(actual)) != len(actual) or set(actual) != expected:
            raise ValueError("tasks must contain exactly one ordered layer set per explicit buyer market")
        hypothesis_ids = {item.hypothesis_id for item in self.hypotheses}
        task_ids = {item.task_id for item in self.tasks}
        if len(task_ids) != len(self.tasks):
            raise ValueError("task IDs must be unique")
        by_id = {task.task_id: task for task in self.tasks}
        by_market_layer = {(task.buyer_market_country, task.layer): task for task in self.tasks}
        buyer_hypothesis_ids = {
            item.hypothesis_id for item in self.hypotheses
            if item.kind in {
                HypothesisKind.BUYER_SEGMENT,
                HypothesisKind.CUSTOMER_PROBLEM,
                HypothesisKind.DEMAND,
            }
        }
        for task in self.tasks:
            if (
                task.signal_id != self.signal_id
                or task.product_service_id != self.product_service_id
                or task.product_name != self.product_name
            ):
                raise ValueError("every task must preserve exact signal and product identity")
            if not set(task.hypothesis_ids).issubset(hypothesis_ids):
                raise ValueError("task hypotheses must be exact references from the signal")
            if not set(task.hypothesis_ids).issubset(buyer_hypothesis_ids):
                raise ValueError("task hypotheses must be buyer-segment, customer-problem or demand hypotheses")
            if not set(task.depends_on).issubset(task_ids):
                raise ValueError("task dependencies must reference this plan")
            if task.task_id != IntakeBuyerResearchPlanBuilder._task_id(
                self.signal_id, self.signal_version, self.scope, self.product_service_id,
                self.product_name, task.buyer_market_country, task.layer,
            ):
                raise ValueError("task ID does not match its exact plan identity")
            layer_index = tuple(BuyerResearchLayer).index(task.layer)
            expected_dependencies = () if layer_index == 0 else (
                by_market_layer[(task.buyer_market_country, tuple(BuyerResearchLayer)[layer_index - 1])].task_id,
            )
            if task.depends_on != expected_dependencies:
                raise ValueError("buyer research dependencies must follow the fixed four-layer sequence")
        if any(task.execution_enabled or task.source_ids for task in self.tasks):
            raise ValueError("buyer research plan cannot select sources or enable execution")

    @property
    def is_blocked(self) -> bool:
        return bool(self.blocking_gaps)

    @property
    def execution_enabled(self) -> bool:
        return False


class IntakeBuyerResearchPlanBuilder:
    """Build draft buyer-research layers from explicit, scoped intake references."""

    _LAYERS = (
        BuyerResearchLayer.BUYER_SEGMENT_DISCOVERY,
        BuyerResearchLayer.BUYER_ORGANIZATION_DISCOVERY,
        BuyerResearchLayer.BUYER_NEED_EVIDENCE_REVIEW,
        BuyerResearchLayer.BUYER_QUALIFICATION_REVIEW,
    )

    def build(
        self,
        signal: TIAIntakeSignal,
        *,
        product_identity: ProductServiceIdentity,
        buyer_market_countries: tuple[str, ...] = (),
    ) -> IntakeBuyerResearchPlanDraft:
        if not isinstance(signal, TIAIntakeSignal):
            raise TypeError("signal must be a TIAIntakeSignal")
        if not isinstance(product_identity, ProductServiceIdentity):
            raise TypeError("product_identity must be a ProductServiceIdentity")
        if product_identity.scope != signal.scope:
            raise ValueError("product identity must match the exact intake signal scope")
        if product_identity.lifecycle_state is not ProductServiceLifecycleState.ACTIVE:
            raise ValueError("buyer research requires an ACTIVE product/service identity")
        if product_identity.product_service_id not in signal.product_service_refs:
            raise ValueError("product identity must be explicitly referenced by the intake signal")
        if not isinstance(buyer_market_countries, tuple):
            raise ValueError("buyer_market_countries must be an immutable tuple")
        if any(not isinstance(country, str) or not country.strip() for country in buyer_market_countries):
            raise ValueError("buyer market countries must be explicit non-empty strings")
        if len(set(buyer_market_countries)) != len(buyer_market_countries):
            raise ValueError("buyer market country selectors must be unique")

        hypotheses = signal.hypotheses
        buyer_hypothesis_ids = tuple(
            item.hypothesis_id for item in hypotheses
            if item.kind in {
                HypothesisKind.BUYER_SEGMENT,
                HypothesisKind.CUSTOMER_PROBLEM,
                HypothesisKind.DEMAND,
            }
        )
        gaps = [
            "D03_SOURCE_COVERAGE_NOT_RESOLVED_SOURCE_SELECTION_DISABLED",
            "PLANNING_ONLY_NO_EXTERNAL_RESEARCH_OR_OUTREACH_AUTHORIZED",
        ]
        if not buyer_market_countries:
            gaps.append("NO_EXPLICIT_BUYER_MARKET_COUNTRY_SELECTOR")
        if not any(item.kind is HypothesisKind.BUYER_SEGMENT for item in hypotheses):
            gaps.append("BUYER_SEGMENT_HYPOTHESIS_NOT_YET_RECORDED")
        if not any(item.kind is HypothesisKind.DEMAND for item in hypotheses):
            gaps.append("BUYER_DEMAND_REMAINS_UNHYPOTHESIZED")

        tasks: list[BuyerResearchTaskDraft] = []
        for country in buyer_market_countries:
            prior: dict[BuyerResearchLayer, str] = {}
            for layer in self._LAYERS:
                dependencies = () if layer is self._LAYERS[0] else (prior[self._LAYERS[self._LAYERS.index(layer) - 1]],)
                task = BuyerResearchTaskDraft(
                    task_id=self._task_id(
                        signal.signal_id, signal.version, signal.scope,
                        product_identity.product_service_id, product_identity.canonical_name,
                        country, layer,
                    ),
                    layer=layer,
                    signal_id=signal.signal_id,
                    product_service_id=product_identity.product_service_id,
                    product_name=product_identity.canonical_name,
                    buyer_market_country=country,
                    hypothesis_ids=buyer_hypothesis_ids,
                    depends_on=dependencies,
                )
                tasks.append(task)
                prior[layer] = task.task_id

        return IntakeBuyerResearchPlanDraft(
            signal_id=signal.signal_id,
            signal_version=signal.version,
            scope=signal.scope,
            product_service_id=product_identity.product_service_id,
            product_name=product_identity.canonical_name,
            buyer_market_countries=buyer_market_countries,
            hypotheses=hypotheses,
            tasks=tuple(tasks),
            blocking_gaps=tuple(dict.fromkeys(gaps)),
        )

    @staticmethod
    def _task_id(
        signal_id: str,
        signal_version: int,
        scope: Scope,
        product_service_id: str,
        product_name: str,
        country: str,
        layer: BuyerResearchLayer,
    ) -> str:
        identity = {
            "signal_id": signal_id,
            "signal_version": signal_version,
            "scope": {
                "group_id": scope.group_id,
                "company_id": scope.company_id,
                "business_id": scope.business_id,
            },
            "product_service_id": product_service_id,
            "product_name": product_name,
            "buyer_market_country": country,
            "layer": layer.value,
        }
        encoded = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return sha256(encoded).hexdigest()
