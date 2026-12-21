"""Restart-safe replay of open TIA reconciliation incident projections.

The reconciliation case is the durable work source. Every scan may replay an
OPEN case; the Foundation invoker and incident/inbox application services make
the projection authorized and idempotent. This module creates no second queue.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from group_foundation.models import Scope

from .reconciliation import ReconciliationCase, ReconciliationCaseRepository, ReconciliationStatus


class TIAIncidentProjectionContextResolver(Protocol):
    async def resolve(self, case: ReconciliationCase):
        """Return a fresh execution context for this exact case, role and scope."""


class TIAIncidentProjectionInvoker(Protocol):
    def project(self, execution_context, case: ReconciliationCase):
        """Authenticate through Foundation and idempotently project the case."""


@dataclass(frozen=True, slots=True)
class TIAIncidentProjectionRecoveryReport:
    examined: int
    projected_case_ids: tuple[str, ...]
    failed_case_ids: tuple[str, ...]
    skipped_case_ids: tuple[str, ...]

    @property
    def projected(self) -> int:
        return len(self.projected_case_ids)

    @property
    def failed(self) -> int:
        return len(self.failed_case_ids)

    @property
    def skipped(self) -> int:
        return len(self.skipped_case_ids)


class TIAIncidentProjectionRecoveryWorker:
    """Replay all standard OPEN cases for one exact Business scope.

    There is deliberately no mutable "processed" marker: a crash at any point
    leaves the reconciliation case OPEN, so the next scan retries it. Successful
    replays are harmless because the existing incident/inbox services use stable
    source identity and idempotent create-or-confirm semantics. Each case gets a
    newly resolved execution context and the invoker reauthenticates with
    Foundation immediately before projection.
    """

    def __init__(
        self,
        *,
        cases: ReconciliationCaseRepository,
        context_resolver: TIAIncidentProjectionContextResolver,
        invoker: TIAIncidentProjectionInvoker,
    ) -> None:
        if not callable(getattr(cases, "list_open", None)):
            raise TypeError("A scoped reconciliation case repository is required")
        if not callable(getattr(context_resolver, "resolve", None)):
            raise TypeError("A fresh execution-context resolver is required")
        if not callable(getattr(invoker, "project", None)):
            raise TypeError("A Foundation-authenticated incident projection invoker is required")
        self.cases = cases
        self.context_resolver = context_resolver
        self.invoker = invoker

    async def run_once(self, *, scope: Scope) -> TIAIncidentProjectionRecoveryReport:
        if (
            not isinstance(scope, Scope)
            or not scope.group_id
            or not scope.company_id
            or not scope.business_id
        ):
            raise ValueError("Recovery requires exact Group, Company and Business scope")

        open_cases = await self.cases.list_open(scope=scope)
        projected: list[str] = []
        failed: list[str] = []
        skipped: list[str] = []
        for case in open_cases:
            case_id = getattr(case, "case_id", "")
            if (
                not isinstance(case, ReconciliationCase)
                or case.status != ReconciliationStatus.OPEN
                or case.scope != scope
                or not isinstance(case_id, str)
                or not case_id.strip()
            ):
                # Usage-overrun cases have their own approval/projection path;
                # never coerce them into the provider-reconciliation contract.
                skipped.append(case_id if isinstance(case_id, str) and case_id else "<invalid-case>")
                continue
            try:
                execution_context = await self.context_resolver.resolve(case)
                self.invoker.project(execution_context, case)
            except Exception:
                # Keep the durable case OPEN and continue the batch. Do not
                # expose exception text, credentials or provider evidence here.
                failed.append(case.case_id)
                continue
            projected.append(case.case_id)

        return TIAIncidentProjectionRecoveryReport(
            examined=len(open_cases),
            projected_case_ids=tuple(projected),
            failed_case_ids=tuple(failed),
            skipped_case_ids=tuple(skipped),
        )
