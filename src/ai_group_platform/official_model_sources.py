"""Reviewed allowlist of official public model-catalogue and pricing sources.

These are source definitions only. Seeding does not fetch content, approve
providers, authorize data transfer, or configure a live model route.
"""
from __future__ import annotations

from .model_research_sources import (
    ModelResearchSource,
    ModelResearchSourceConflict,
    ModelResearchSourceSnapshot,
    SQLiteModelResearchSourceRegistry,
)


OFFICIAL_MODEL_RESEARCH_ALLOWED_HOSTS = frozenset({
    "aistudio.google.com",
    "developers.openai.com",
    "platform.openai.com",
    "platform.claude.com",
})


OFFICIAL_MODEL_RESEARCH_SOURCES = (
    ModelResearchSource(
        source_id="google-gemini-model-catalog",
        provider_id="google",
        label="Gemini Developer API model catalogue",
        url="https://aistudio.google.com/docs/models",
        publisher="Google AI for Developers",
        source_kind="model_catalog",
        check_interval_seconds=86400,
        freshness_ttl_seconds=172800,
    ),
    ModelResearchSource(
        source_id="google-gemini-api-pricing",
        provider_id="google",
        label="Gemini Developer API pricing",
        url="https://aistudio.google.com/docs/pricing",
        publisher="Google AI for Developers",
        source_kind="pricing",
        check_interval_seconds=86400,
        freshness_ttl_seconds=172800,
    ),
    ModelResearchSource(
        source_id="openai-api-model-catalog",
        provider_id="openai",
        label="OpenAI API model catalogue",
        url="https://developers.openai.com/api/docs/models",
        publisher="OpenAI",
        source_kind="model_catalog",
        check_interval_seconds=86400,
        freshness_ttl_seconds=172800,
    ),
    ModelResearchSource(
        source_id="openai-api-pricing",
        provider_id="openai",
        label="OpenAI API pricing",
        url="https://platform.openai.com/pricing",
        publisher="OpenAI",
        source_kind="pricing",
        check_interval_seconds=86400,
        freshness_ttl_seconds=172800,
    ),
    ModelResearchSource(
        source_id="anthropic-claude-model-catalog",
        provider_id="anthropic",
        label="Claude Platform models overview",
        url="https://platform.claude.com/docs/en/about-claude/models/overview",
        publisher="Anthropic",
        source_kind="model_catalog",
        check_interval_seconds=86400,
        freshness_ttl_seconds=172800,
    ),
    ModelResearchSource(
        source_id="anthropic-claude-api-pricing",
        provider_id="anthropic",
        label="Claude Platform API pricing",
        url="https://platform.claude.com/docs/en/about-claude/pricing",
        publisher="Anthropic",
        source_kind="pricing",
        check_interval_seconds=86400,
        freshness_ttl_seconds=172800,
    ),
)


def seed_official_model_research_sources(
    registry: SQLiteModelResearchSourceRegistry,
    *,
    actor_id: str,
) -> tuple[ModelResearchSourceSnapshot, ...]:
    """Idempotently register reviewed source definitions without overwriting edits."""
    if not isinstance(registry, SQLiteModelResearchSourceRegistry):
        raise TypeError("a model research source registry is required")
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise ValueError("actor_id is required")
    snapshots = []
    for source in OFFICIAL_MODEL_RESEARCH_SOURCES:
        current_version = registry.current_version(source.source_id)
        if current_version == 0:
            snapshots.append(registry.save_source(
                source,
                actor_id=actor_id,
                change_reason="seed reviewed official public source definition",
                expected_version=0,
            ))
            continue
        current = registry.get_current_source(source.source_id)
        if current.source != source:
            raise ModelResearchSourceConflict(
                f"official source {source.source_id} already exists with a different definition; review manually"
            )
        snapshots.append(current)
    return tuple(snapshots)
