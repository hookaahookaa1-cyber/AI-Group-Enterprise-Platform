"""Portable JSON codec for TIA-owned evidence and claim-assessment associations."""
from __future__ import annotations

import json

from group_foundation.models import Scope

from .models import (
    ClaimAssessment, EvidenceClassification, EvidenceItem, EvidencePolarity,
)


def dump_evidence(item: EvidenceItem) -> str:
    return json.dumps({
        "evidence_id": item.evidence_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "subject_type": item.subject_type,
        "subject_id": item.subject_id,
        "claim_key": item.claim_key,
        "source_url": item.source_url,
        "source_name": item.source_name,
        "collected_at": item.collected_at,
        "observation": item.observation,
        "polarity": item.polarity.value,
        "source_published_at": item.source_published_at,
        "source_context": item.source_context,
    }, separators=(",", ":"), sort_keys=True)


def load_evidence(raw: str) -> EvidenceItem:
    data = json.loads(raw)
    scope = data["scope"]
    return EvidenceItem(
        evidence_id=data["evidence_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        subject_type=data["subject_type"],
        subject_id=data["subject_id"],
        claim_key=data["claim_key"],
        source_url=data["source_url"],
        source_name=data["source_name"],
        collected_at=data["collected_at"],
        observation=data["observation"],
        polarity=EvidencePolarity(data["polarity"]),
        source_published_at=data.get("source_published_at"),
        source_context=data.get("source_context", ""),
    )


def dump_assessment(item: ClaimAssessment) -> str:
    return json.dumps({
        "assessment_id": item.assessment_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "subject_type": item.subject_type,
        "subject_id": item.subject_id,
        "claim_key": item.claim_key,
        "classification": item.classification.value,
        "evidence_ids": list(item.evidence_ids),
        "rationale": item.rationale,
        "assessed_by": item.assessed_by,
        "assessed_at": item.assessed_at,
    }, separators=(",", ":"), sort_keys=True)


def load_assessment(raw: str) -> ClaimAssessment:
    data = json.loads(raw)
    scope = data["scope"]
    return ClaimAssessment(
        assessment_id=data["assessment_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        subject_type=data["subject_type"],
        subject_id=data["subject_id"],
        claim_key=data["claim_key"],
        classification=EvidenceClassification(data["classification"]),
        evidence_ids=tuple(data["evidence_ids"]),
        rationale=data["rationale"],
        assessed_by=data["assessed_by"],
        assessed_at=data["assessed_at"],
    )
