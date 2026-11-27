"""Trusted application facade for TIA business operations.

All protected operations require a Foundation-issued trusted request context,
exact Business scope, and an active Owner-governed permission grant. The TIA
repositories remain persistence adapters and are not authorization boundaries.
"""

from __future__ import annotations

from dataclasses import replace
from uuid import uuid4

from group_foundation.repository import AuditEvent
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext

from tia.companies.models import CounterpartyProfile
from tia.companies.sqlite_repository import SQLiteCounterpartyRepository
from tia.discovery.ingestion import DiscoveryIngestionService, DiscoveryRunResult
from tia.discovery.ports import DiscoveryAdapter
from tia.evidence.models import EvidenceItem
from tia.evidence.sqlite_repository import SQLiteTIAEvidenceRepository
from tia.requests.models import TradeRequest
from tia.requests.sqlite_repository import SQLiteTradeRequestRepository
from tia.verification.service import CounterpartyVerificationService
from tia.verification.models import VerificationCheck, VerificationOutcome
from tia.website_intelligence.inspection import WebsiteInspectionService
from tia.website_intelligence.ports import WebsiteInspectionAdapter


class TIAAuthorizationError(PermissionError):
    """Raised when a TIA operation lacks trusted, scoped authorization."""


class TIAApplication:
    """Coordinates TIA modules through Foundation authentication and audit."""

    def __init__(
        self,
        foundation,
        *,
        trade_requests: SQLiteTradeRequestRepository,
        counterparties: SQLiteCounterpartyRepository,
        evidence: SQLiteTIAEvidenceRepository,
        discovery: DiscoveryIngestionService,
        verification: CounterpartyVerificationService,
        website_inspection: WebsiteInspectionService,
    ) -> None:
        self.foundation = foundation
        self.trade_requests = trade_requests
        self.counterparties = counterparties
        self.evidence = evidence
        self.discovery = discovery
        self.verification = verification
        self.website_inspection = website_inspection

    def _authorize(self, context: TrustedRequestContext, permission: str, scope) -> str:
        self.foundation.check_scope_access_as(
            context, permission=permission, scope=scope,
        )
        return context.principal.employee_id

    def _audit(self, actor_id: str, action: str, resource_type: str, resource_id: str, business_id: str) -> None:
        self.foundation.repository.append_audit(AuditEvent(
            event_id=f"tia-audit:{uuid4().hex}",
            actor_id=actor_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            scope_key=f"business:{business_id}",
            outcome="completed",
        ))

    def create_trade_request_as(
        self, context: TrustedRequestContext, request: TradeRequest,
    ) -> TradeRequest:
        actor = self._authorize(context, "tia.request.create", request.scope)
        stored = replace(request, created_by=actor)
        with self.foundation.repository.transaction():
            self.trade_requests.create(stored)
            self._audit(actor, "tia.request.create", "trade_request", stored.request_id, stored.scope.business_id)
        return stored

    def get_trade_request_as(
        self, context: TrustedRequestContext, *, request_id: str, business_id: str,
    ) -> TradeRequest:
        actor = self._authorize_business(context, "tia.request.read", business_id)
        request = self.trade_requests.get_for_business(request_id, business_id=business_id)
        self._audit(actor, "tia.request.read", "trade_request", request_id, business_id)
        return request

    def _authorize_business(self, context: TrustedRequestContext, permission: str, business_id: str) -> str:
        business = self.foundation.repository.businesses.get(business_id)
        if business is None:
            self.foundation.check_business_access_as(
                context, permission=permission, business_id=business_id,
            )
        return self._authorize(
            context, permission,
            Scope(business.group_id, business.company_id, business.business_id),
        )

    def create_counterparty_as(
        self, context: TrustedRequestContext, item: CounterpartyProfile,
    ) -> CounterpartyProfile:
        actor = self._authorize(context, "tia.counterparty.create", item.scope)
        with self.foundation.repository.transaction():
            self.counterparties.create(item)
            self._audit(actor, "tia.counterparty.create", "counterparty", item.counterparty_id, item.scope.business_id)
        return item

    def get_counterparty_as(
        self, context: TrustedRequestContext, *, counterparty_id: str, business_id: str,
    ) -> CounterpartyProfile:
        actor = self._authorize_business(context, "tia.counterparty.read", business_id)
        item = self.counterparties.get(counterparty_id, business_id=business_id)
        self._audit(actor, "tia.counterparty.read", "counterparty", counterparty_id, business_id)
        return item

    def add_evidence_as(
        self, context: TrustedRequestContext, item: EvidenceItem,
    ) -> EvidenceItem:
        actor = self._authorize(context, "tia.evidence.add", item.scope)
        if item.subject_type == "counterparty":
            self.counterparties.get(item.subject_id, business_id=item.scope.business_id)
        elif item.subject_type == "trade_request":
            self.trade_requests.get_for_business(item.subject_id, business_id=item.scope.business_id)
        else:
            raise ValueError("TIA evidence must reference a registered counterparty or trade request")
        with self.foundation.repository.transaction():
            self.evidence.add_evidence(item)
            self._audit(actor, "tia.evidence.add", "evidence", item.evidence_id, item.scope.business_id)
        return item

    def run_discovery_as(
        self, context: TrustedRequestContext, *,
        request_id: str, business_id: str, adapter: DiscoveryAdapter,
    ) -> DiscoveryRunResult:
        actor = self._authorize_business(context, "tia.discovery.run", business_id)
        request = self.trade_requests.get_for_business(request_id, business_id=business_id)
        with self.foundation.repository.transaction():
            result = self.discovery.run(request, adapter)
            self._audit(actor, "tia.discovery.run", "trade_request", request.request_id, business_id)
        return result

    def inspect_counterparty_website_as(
        self, context: TrustedRequestContext, *,
        counterparty_id: str, business_id: str,
        adapter: WebsiteInspectionAdapter,
    ) -> tuple[EvidenceItem, ...]:
        actor = self._authorize_business(context, "tia.website.inspect", business_id)
        item = self.counterparties.get(counterparty_id, business_id=business_id)
        with self.foundation.repository.transaction():
            records = self.website_inspection.inspect(item, adapter)
            for record in records:
                self._audit(actor, "tia.evidence.add.website_inspection", "evidence", record.evidence_id, business_id)
            self._audit(actor, "tia.website.inspect", "counterparty", counterparty_id, business_id)
        return records

    def record_verification_as(
        self, context: TrustedRequestContext, *,
        counterparty_id: str, business_id: str, criterion_key: str,
        outcome: VerificationOutcome, evidence_ids: tuple[str, ...],
        rationale: str, reviewed_at: str,
    ) -> VerificationCheck:
        actor = self._authorize_business(context, "tia.verification.record", business_id)
        item = self.counterparties.get(counterparty_id, business_id=business_id)
        with self.foundation.repository.transaction():
            check = self.verification.record(
                business_id=business_id,
                group_id=item.scope.group_id,
                counterparty_id=counterparty_id,
                criterion_key=criterion_key,
                outcome=outcome,
                evidence_ids=evidence_ids,
                rationale=rationale,
                reviewed_by=actor,
                reviewed_at=reviewed_at,
            )
            self._audit(actor, "tia.verification.record", "verification_check", check.check_id, business_id)
        return check
