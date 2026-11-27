"""Event-driven scheduling helpers for official model-research source checks.

The checker is injected by the application. This module performs no network
access and does not promote candidate facts or change model routing.
"""
from __future__ import annotations

from datetime import datetime
from hashlib import sha256
from typing import Callable

from .contracts import EventContract, EventContractRegistry, JsonKind
from .events import EventEnvelope
from .model_research_sources import (
    ModelResearchObservation,
    ModelResearchSource,
    ModelResearchSourceSnapshot,
    SQLiteModelResearchSourceRegistry,
)
from .scheduler import MisfirePolicy, RecurringSchedule, SQLiteRecurringScheduler


MODEL_RESEARCH_SOURCE_CHECK_EVENT = "ai.model_research.source_check_requested"


def register_model_research_event_contract(registry: EventContractRegistry) -> None:
    """Register the exact payload contract required by the scheduled source worker."""
    if registry.supports_event_type(MODEL_RESEARCH_SOURCE_CHECK_EVENT):
        raise ValueError("model research source-check event contract is already registered")
    registry.register(EventContract(
        event_type=MODEL_RESEARCH_SOURCE_CHECK_EVENT,
        schema_version=1,
        required_fields={"source_id": JsonKind.STRING},
    ))


def create_model_research_source_schedule(
    scheduler: SQLiteRecurringScheduler,
    source: ModelResearchSource | ModelResearchSourceSnapshot,
    *,
    business_id: str,
    next_run_at: datetime,
    correlation_id: str,
) -> RecurringSchedule:
    """Persist one coalescing recurring check schedule for an enabled source."""
    definition = source.source if isinstance(source, ModelResearchSourceSnapshot) else source
    if not isinstance(definition, ModelResearchSource):
        raise TypeError("source must be a ModelResearchSource or source snapshot")
    if not definition.enabled:
        raise ValueError("disabled research sources cannot be scheduled")
    if not isinstance(scheduler, SQLiteRecurringScheduler):
        raise TypeError("a configured SQLiteRecurringScheduler is required")
    key = sha256(definition.source_id.encode("utf-8")).hexdigest()[:32]
    schedule = RecurringSchedule(
        schedule_id=f"model-research:{key}",
        business_id=business_id,
        event_type=MODEL_RESEARCH_SOURCE_CHECK_EVENT,
        payload={"source_id": definition.source_id},
        correlation_id=correlation_id,
        interval_seconds=definition.check_interval_seconds,
        next_run_at=next_run_at,
        schema_version=1,
        misfire_policy=MisfirePolicy.COALESCE,
    )
    scheduler.create(schedule)
    return schedule


SourceChecker = Callable[
    [ModelResearchSource, ModelResearchObservation | None],
    ModelResearchObservation,
]


class ModelResearchSourceCheckHandler:
    """Worker handler that records injected official-source observations."""

    def __init__(
        self,
        registry: SQLiteModelResearchSourceRegistry,
        checker: SourceChecker,
    ) -> None:
        if not isinstance(registry, SQLiteModelResearchSourceRegistry):
            raise TypeError("a ModelResearchSourceRegistry is required")
        if not callable(checker):
            raise TypeError("an injected source checker is required")
        self.registry = registry
        self.checker = checker

    def __call__(self, connection, envelope: EventEnvelope) -> None:
        if envelope.event_type != MODEL_RESEARCH_SOURCE_CHECK_EVENT or envelope.schema_version != 1:
            raise ValueError("unsupported model research event")
        source_id = envelope.payload.get("source_id")
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError("model research event requires a source_id")
        source = self.registry.get_current_source(source_id).source
        if not source.enabled:
            return
        latest_success = self.registry.freshness(source_id).latest_success
        observation = self.checker(source, latest_success)
        if not isinstance(observation, ModelResearchObservation):
            raise TypeError("source checker must return a ModelResearchObservation")
        if observation.source_id != source_id:
            raise ValueError("source checker returned an observation for a different source")
        self.registry.record_observation(observation)
