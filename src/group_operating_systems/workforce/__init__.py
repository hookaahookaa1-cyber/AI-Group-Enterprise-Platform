"""Shared workforce capability primitives; human HR and AI-agent profiles remain separate."""

from .competency_taxonomy import (
    CompetencyAlias,
    CompetencyDefinition,
    CompetencyTaxonomy,
    TaxonomyStatus,
)

__all__ = [
    "CompetencyAlias",
    "CompetencyDefinition",
    "CompetencyTaxonomy",
    "TaxonomyStatus",
]
