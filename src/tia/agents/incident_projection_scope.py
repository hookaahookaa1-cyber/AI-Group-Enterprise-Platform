"""Foundation-assigned Business scope enumeration and in-loop recovery orchestration."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from group_foundation.models import IdentityStatus, Scope
from .execution import AgentWorkerIdentityDenied
from .incident_projection_recovery import (
    TIAIncidentProjectionRecoveryReport, TIAIncidentProjectionRecoveryWorker,
)


class TIAFoundationIncidentProjectionScopeProvider:
    """Enumerate only Business scopes with an active virtual-agent role assignment.

    The returned scopes are a discovery boundary, not permission to project.
    The recovery worker's Foundation invoker still authenticates the originating
    case identity and checks all fixed incident/notification permissions per case.
    """

    def __init__(self, workforce_port: Any, *, worker_role_id: str) -> None:
        required = (
            "get_worker_directory_record", "list_active_business_scopes",
            "has_active_assignment",
        )
        if workforce_port is None or any(not callable(getattr(workforce_port, name, None)) for name in required):
            raise TypeError("Foundation workforce port lacks exact Business-scope enumeration")
        if not isinstance(worker_role_id, str) or not worker_role_id.startswith("tia.agent."):
            raise ValueError("worker_role_id must be an exact TIA role ID")
        self.workforce_port = workforce_port
        self.worker_role_id = worker_role_id

    def _require_active_virtual_identity(self, worker_id: str) -> None:
        if not isinstance(worker_id, str) or not worker_id.strip() or len(worker_id) > 160:
            raise AgentWorkerIdentityDenied("Recovery worker identity is invalid")
        record = self.workforce_port.get_worker_directory_record(worker_id)
        if (
            record is None or record.employee_id != worker_id
            or record.workforce_type != "virtual" or len(record.identities) != 1
        ):
            raise AgentWorkerIdentityDenied("Recovery worker must have one registered virtual-agent identity")
        identity = record.identities[0]
        if (
            identity.employee_id != worker_id
            or identity.principal_type != "virtual_agent"
            or identity.status != IdentityStatus.ACTIVE
        ):
            raise AgentWorkerIdentityDenied("Recovery worker virtual-agent identity is not active and exact")

    def list_scopes(self, worker_id: str) -> tuple[Scope, ...]:
        self._require_active_virtual_identity(worker_id)
        scopes = self.workforce_port.list_active_business_scopes(
            worker_id, role_id=self.worker_role_id,
        )
        if not isinstance(scopes, tuple) or any(
            not isinstance(scope, Scope)
            or not all(
                isinstance(value, str) and value.strip()
                for value in (scope.group_id, scope.company_id, scope.business_id)
            )
            for scope in scopes
        ):
            raise TypeError("Foundation workforce port returned an invalid Business scope list")
        if len(set(scopes)) != len(scopes):
            raise ValueError("Foundation workforce port returned duplicate Business scopes")
        return tuple(sorted(scopes, key=lambda item: (item.group_id, item.company_id, item.business_id)))

    def is_currently_authorized(self, worker_id: str, scope: Scope) -> bool:
        self._require_active_virtual_identity(worker_id)
        if not isinstance(scope, Scope) or not all((scope.group_id, scope.company_id, scope.business_id)):
            return False
        return self.workforce_port.has_active_assignment(
            worker_id, scope=scope, allowed_role_ids=(self.worker_role_id,),
        )


@dataclass(frozen=True, slots=True)
class TIAIncidentProjectionRecoveryRun:
    scopes: tuple[Scope, ...]
    reports: tuple[TIAIncidentProjectionRecoveryReport, ...]
    denied_scopes: int = 0

    @property
    def scope_count(self) -> int:
        return len(self.reports)

    @property
    def examined(self) -> int:
        return sum(item.examined for item in self.reports)

    @property
    def projected(self) -> int:
        return sum(len(item.projected_case_ids) for item in self.reports)

    @property
    def failed(self) -> int:
        return sum(len(item.failed_case_ids) for item in self.reports)

    @property
    def skipped(self) -> int:
        return sum(len(item.skipped_case_ids) for item in self.reports) + self.denied_scopes


class TIAIncidentProjectionRecoveryRunner:
    """Run recovery for currently assigned Business scopes inside the caller's worker loop."""

    def __init__(
        self, *, scope_provider: TIAFoundationIncidentProjectionScopeProvider,
        recovery_worker: TIAIncidentProjectionRecoveryWorker,
    ) -> None:
        if not callable(getattr(scope_provider, "list_scopes", None)) or not callable(
            getattr(scope_provider, "is_currently_authorized", None)
        ):
            raise TypeError("an exact Foundation-backed scope provider is required")
        if not callable(getattr(recovery_worker, "run_once", None)):
            raise TypeError("a TIAIncidentProjectionRecoveryWorker is required")
        self.scope_provider = scope_provider
        self.recovery_worker = recovery_worker

    async def run_once(self, *, worker_id: str) -> TIAIncidentProjectionRecoveryRun:
        if not isinstance(worker_id, str) or not worker_id.strip() or len(worker_id) > 160:
            raise AgentWorkerIdentityDenied("Recovery worker identity is invalid")
        scopes = self.scope_provider.list_scopes(worker_id)
        reports = []
        denied = 0
        for scope in scopes:
            # Revalidate assignment immediately before reading cases for this scope.
            if not self.scope_provider.is_currently_authorized(worker_id, scope):
                denied += 1
                continue
            reports.append(await self.recovery_worker.run_once(scope=scope))
        return TIAIncidentProjectionRecoveryRun(
            scopes=tuple(scopes), reports=tuple(reports), denied_scopes=denied,
        )
