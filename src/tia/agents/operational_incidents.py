"""Project open TIA provider-reconciliation cases into the existing Group incident/inbox.

This is an application-service bridge only. It deliberately reuses the trusted
incident and notification services and does not create a parallel queue/store.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from typing import Callable

from ai_group_platform.incidents import IncidentNotFound, IncidentSeverity
from ai_group_platform.incident_workflow import IncidentApplicationService
from ai_group_platform.internal_notifications import InternalNotificationService
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext

from .reconciliation import ReconciliationCase, ReconciliationStatus


class TIAIncidentProjectionError(RuntimeError):
    """A reconciliation case could not be safely projected into Group operations."""


@dataclass(frozen=True, slots=True)
class TIAIncidentProjection:
    case_id: str
    incident_id: str
    notification_id: str
    created_incident: bool


class TIAReconciliationIncidentProjector:
    """Idempotently project one OPEN provider case into existing Group operations.

    The caller must provide a live Foundation TrustedRequestContext with exact
    permissions for incident read/create and notification create. Severity and
    role queue are explicit composition policy; neither is inferred here.
    """

    SOURCE_TYPE = "tia.provider.reconciliation"
    REASON_CODE = "TIA_PROVIDER_OUTCOME_UNKNOWN"
    NOTIFICATION_TYPE = "TIA_PROVIDER_OUTCOME_UNKNOWN"

    def __init__(
        self,
        *,
        incident_service: IncidentApplicationService,
        notification_service: InternalNotificationService,
        severity: IncidentSeverity,
        recipient_role: str,
        clock: Callable[[], datetime],
    ) -> None:
        if not isinstance(incident_service, IncidentApplicationService):
            raise TypeError("A trusted IncidentApplicationService is required")
        if not isinstance(notification_service, InternalNotificationService):
            raise TypeError("A trusted InternalNotificationService is required")
        if not isinstance(severity, IncidentSeverity):
            raise ValueError("Incident severity must be explicitly configured")
        if not isinstance(recipient_role, str) or not recipient_role.strip() or len(recipient_role) > 128:
            raise ValueError("An explicitly configured role queue is required")
        if not callable(clock):
            raise TypeError("A timezone-aware clock is required")
        self.incident_service = incident_service
        self.notification_service = notification_service
        self.severity = severity
        self.recipient_role = recipient_role
        self.clock = clock

    @staticmethod
    def _incident_id(scope: Scope, source_type: str, source_event_id: str) -> str:
        material = "\0".join((
            scope.group_id, scope.company_id, scope.business_id,
            source_type, source_event_id,
        ))
        return "INC-TIA-" + sha256(material.encode("utf-8")).hexdigest()

    def project(
        self,
        context: TrustedRequestContext,
        case: ReconciliationCase,
        *,
        scope: Scope,
    ) -> TIAIncidentProjection:
        if not isinstance(context, TrustedRequestContext):
            raise TIAIncidentProjectionError("A live trusted Foundation context is required")
        if not isinstance(case, ReconciliationCase) or case.status != ReconciliationStatus.OPEN:
            raise TIAIncidentProjectionError("Only an OPEN provider reconciliation case can be projected")
        if not isinstance(scope, Scope) or scope != case.scope or not all((
            scope.group_id, scope.company_id, scope.business_id,
        )):
            raise TIAIncidentProjectionError("Exact Group/Company/Business case scope is required")
        if not isinstance(case.case_id, str) or not case.case_id.strip() or len(case.case_id) > 256:
            raise TIAIncidentProjectionError("A bounded source case identity is required")

        incident_id = self._incident_id(scope, self.SOURCE_TYPE, case.case_id)
        try:
            existing = self.incident_service.get(context, incident_id, scope=scope)
        except IncidentNotFound:
            occurred_at = self.clock()
        else:
            # Reuse the first committed source timestamp. This allows a retry
            # after notification failure without mutating incident identity.
            occurred_at = existing.opened_at
        if not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
            raise TIAIncidentProjectionError("Projection clock must return a timezone-aware datetime")

        incident, created = self.incident_service.open_from_source(
            context,
            scope=scope,
            source_type=self.SOURCE_TYPE,
            source_event_id=case.case_id,
            severity=self.severity,
            reason_code=self.REASON_CODE,
            occurred_at=occurred_at,
        )
        notification = self.notification_service.create_incident_notification(
            context,
            scope=scope,
            source_type=self.SOURCE_TYPE,
            source_event_id=case.case_id,
            incident_id=incident.incident_id,
            recipient_role=self.recipient_role,
            occurred_at=incident.opened_at,
            notification_type=self.NOTIFICATION_TYPE,
        )
        return TIAIncidentProjection(
            case_id=case.case_id,
            incident_id=incident.incident_id,
            notification_id=notification.notification_id,
            created_incident=created,
        )
