"""Portable JSON codec for immutable Offer fact/evidence links."""
from __future__ import annotations

import json

from group_foundation.models import Scope

from .models import FieldMappingState, OfferFactEvidenceLink, OfferFactKey


def dump_offer_fact_evidence_link(item: OfferFactEvidenceLink) -> str:
    return json.dumps({
        "link_id": item.link_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "offer_id": item.offer_id,
        "offer_version": item.offer_version,
        "fact_key": item.fact_key.value,
        "fact_value_snapshot": item.fact_value_snapshot,
        "evidence_id": item.evidence_id,
        "source_locator": item.source_locator,
        "extraction_method": item.extraction_method,
        "linked_by": item.linked_by,
        "linked_at": item.linked_at,
        "fact_subkey": item.fact_subkey,
        "state": item.state.value,
        "mapping_reviewed_by": item.mapping_reviewed_by,
        "mapping_reviewed_at": item.mapping_reviewed_at,
        "claim_assessment_ref": item.claim_assessment_ref,
    }, sort_keys=True, separators=(",", ":"))


def load_offer_fact_evidence_link(raw: str) -> OfferFactEvidenceLink:
    data = json.loads(raw)
    scope = data["scope"]
    return OfferFactEvidenceLink(
        link_id=data["link_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        offer_id=data["offer_id"],
        offer_version=data["offer_version"],
        fact_key=OfferFactKey(data["fact_key"]),
        fact_value_snapshot=data["fact_value_snapshot"],
        evidence_id=data["evidence_id"],
        source_locator=data["source_locator"],
        extraction_method=data["extraction_method"],
        linked_by=data["linked_by"],
        linked_at=data["linked_at"],
        fact_subkey=data.get("fact_subkey"),
        state=FieldMappingState(data.get("state", FieldMappingState.UNASSESSED.value)),
        mapping_reviewed_by=data.get("mapping_reviewed_by"),
        mapping_reviewed_at=data.get("mapping_reviewed_at"),
        claim_assessment_ref=data.get("claim_assessment_ref"),
    )

from .models import AnalysisInputEvidenceLink, AnalysisInputKind


def dump_analysis_input_evidence_link(item: AnalysisInputEvidenceLink) -> str:
    return json.dumps({
        "link_id": item.link_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "offer_id": item.offer_id,
        "offer_version": item.offer_version,
        "input_key": item.input_key,
        "input_kind": item.input_kind.value,
        "input_value_snapshot": item.input_value_snapshot,
        "evidence_id": item.evidence_id,
        "source_locator": item.source_locator,
        "extraction_method": item.extraction_method,
        "linked_by": item.linked_by,
        "linked_at": item.linked_at,
        "unit": item.unit,
        "currency": item.currency,
        "base_currency": item.base_currency,
        "state": item.state.value,
        "mapping_reviewed_by": item.mapping_reviewed_by,
        "mapping_reviewed_at": item.mapping_reviewed_at,
    }, sort_keys=True, separators=(",", ":"))


def load_analysis_input_evidence_link(raw: str) -> AnalysisInputEvidenceLink:
    data = json.loads(raw)
    scope = data["scope"]
    return AnalysisInputEvidenceLink(
        link_id=data["link_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        offer_id=data["offer_id"],
        offer_version=data["offer_version"],
        input_key=data["input_key"],
        input_kind=AnalysisInputKind(data["input_kind"]),
        input_value_snapshot=data["input_value_snapshot"],
        evidence_id=data["evidence_id"],
        source_locator=data["source_locator"],
        extraction_method=data["extraction_method"],
        linked_by=data["linked_by"],
        linked_at=data["linked_at"],
        unit=data.get("unit"),
        currency=data.get("currency"),
        base_currency=data.get("base_currency"),
        state=FieldMappingState(data.get("state", FieldMappingState.UNASSESSED.value)),
        mapping_reviewed_by=data.get("mapping_reviewed_by"),
        mapping_reviewed_at=data.get("mapping_reviewed_at"),
    )
