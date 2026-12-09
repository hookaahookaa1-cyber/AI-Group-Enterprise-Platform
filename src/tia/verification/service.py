"""Evidence-bound verification recording for TIA counterparties."""

from __future__ import annotations

from uuid import uuid4

from group_foundation.models import Scope

from tia.evidence.models import EvidencePolarity
from tia.evidence.sqlite_repository import EvidenceNotFound, SQLiteTIAEvidenceRepository

from .models import VerificationCheck, VerificationOutcome
from .sqlite_repository import SQLiteVerificationRepository


class VerificationError(ValueError):
    """Raised when a verification outcome is not supported by its linked evidence."""


class CounterpartyVerificationService:
    """Records criterion-level review; does not issue legal certification."""

    def __init__(
        self,
        evidence_repository: SQLiteTIAEvidenceRepository,
        verification_repository: SQLiteVerificationRepository,
    ) -> None:
        self.evidence_repository = evidence_repository
        self.verification_repository = verification_repository

    def record(
        self, *, business_id: str, group_id: str, counterparty_id: str,
        criterion_key: str, outcome: VerificationOutcome,
        evidence_ids: tuple[str, ...], rationale: str,
        reviewed_by: str, reviewed_at: str, scope: Scope | None = None,
    ) -> VerificationCheck:
        if outcome == VerificationOutcome.UNVERIFIED:
            if evidence_ids:
                raise VerificationError("Unverified outcome must not cite evidence")
            if not isinstance(scope, Scope) or scope.group_id != group_id or scope.business_id != business_id:
                raise VerificationError("Unverified outcome requires the exact counterparty scope")
            check_scope = scope
        else:
            if not evidence_ids:
                raise VerificationError("At least one evidence reference is required")
            check_scope = None
        evidence = []
        for evidence_id in evidence_ids:
            try:
                item = self.evidence_repository.get_evidence(
                    evidence_id, business_id=business_id,
                )
            except EvidenceNotFound as exc:
                raise VerificationError(
                    "Verification evidence must exist in the same Business scope"
                ) from exc
            if item.scope.group_id != group_id or item.subject_type != "counterparty" or item.subject_id != counterparty_id:
                raise VerificationError("Evidence must belong to the exact counterparty and Group")
            if item.claim_key != criterion_key:
                raise VerificationError("Evidence claim key must match the verification criterion")
            evidence.append(item)
        if evidence:
            evidence_scope = evidence[0].scope
            if any(item.scope != evidence_scope for item in evidence):
                raise VerificationError("All verification evidence must share the exact scope")
            if scope is not None and scope != evidence_scope:
                raise VerificationError("Evidence scope must match the counterparty scope")
            check_scope = evidence_scope
        polarities = {item.polarity for item in evidence}
        if outcome == VerificationOutcome.CONFIRMED and EvidencePolarity.SUPPORTS not in polarities:
            raise VerificationError("Confirmed outcome requires at least one supporting source")
        if outcome == VerificationOutcome.NOT_CONFIRMED and EvidencePolarity.CONTRADICTS not in polarities:
            raise VerificationError("Not Confirmed outcome requires at least one contradicting source")
        if outcome == VerificationOutcome.CONFLICTING and not {
            EvidencePolarity.SUPPORTS, EvidencePolarity.CONTRADICTS,
        }.issubset(polarities):
            raise VerificationError("Conflicting outcome requires both supporting and contradicting sources")
        check = VerificationCheck(
            check_id=f"VFY-{uuid4().hex}",
            scope=check_scope,
            counterparty_id=counterparty_id,
            criterion_key=criterion_key,
            outcome=outcome,
            evidence_ids=evidence_ids,
            rationale=rationale,
            reviewed_by=reviewed_by,
            reviewed_at=reviewed_at,
        )
        return self.verification_repository.add(check)
