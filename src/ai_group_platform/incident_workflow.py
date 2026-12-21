"""Trusted, exact-scope incident lifecycle operations over the incident registry."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256

from ai_group_platform.incidents import IncidentNotFound, IncidentStatus, SQLiteIncidentRegistry
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext


class IncidentWorkflowError(RuntimeError):
    pass


class IncidentApplicationService:
    CREATE_PERMISSION = "operations.incident.create"
    PERMISSIONS = {
        IncidentStatus.ACKNOWLEDGED: "operations.incident.acknowledge",
        IncidentStatus.MITIGATING: "operations.incident.mitigate",
        IncidentStatus.RESOLVED: "operations.incident.resolve",
        IncidentStatus.CLOSED: "operations.incident.close",
    }

    def __init__(self, *, registry: SQLiteIncidentRegistry, context_verifier,
                 authorizer, clock):
        self.registry=registry
        self.context_verifier=context_verifier
        self.authorizer=authorizer
        self.clock=clock

    def open_from_source(self, context, *, scope: Scope, source_type: str,
                         source_event_id: str, severity, reason_code: str,
                         occurred_at: datetime):
        """Create or confirm one exact Business incident for a stable source identity."""
        if not isinstance(scope, Scope) or not scope.group_id or not scope.company_id or not scope.business_id:
            raise IncidentWorkflowError("Complete Group/Company/Business scope is required")
        trusted = self._trusted(context, scope, self.CREATE_PERMISSION)
        for name, value, limit in (("source_type", source_type, 128),
                                   ("source_event_id", source_event_id, 256)):
            if (not isinstance(value, str) or not value.strip() or len(value) > limit
                    or any(ord(char) < 32 or ord(char) == 127 for char in value)):
                raise ValueError(f"{name} must be bounded non-control text")
        if not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
            raise ValueError("Source occurrence time must be timezone-aware")
        instant = occurred_at.astimezone(timezone.utc)
        source_material = "\\0".join((scope.group_id, scope.company_id, scope.business_id, source_type, source_event_id))
        source_digest = sha256(source_material.encode("utf-8")).hexdigest()
        incident_id = "INC-TIA-" + source_digest
        fingerprint = "tia-source:" + source_digest
        try:
            existing = self.registry.get(incident_id, business_id=scope.business_id)
        except IncidentNotFound:
            existing = None
        if existing is not None:
            if (existing.service_id, existing.fingerprint, existing.severity,
                existing.reason_code, existing.opened_at) != (
                "TIA-OPERATIONAL", fingerprint, severity, reason_code, instant):
                raise IncidentWorkflowError("Source identity conflicts with existing immutable incident content")
            return existing, False
        incident, created = self.registry.open_or_get(
            business_id=scope.business_id, service_id="TIA-OPERATIONAL",
            fingerprint=fingerprint, severity=severity, reason_code=reason_code,
            incident_id=incident_id, occurred_at=instant,
            actor_id=trusted.principal.employee_id,
        )
        if (incident.incident_id, incident.business_id, incident.service_id,
            incident.fingerprint, incident.severity, incident.reason_code,
            incident.opened_at) != (
            incident_id, scope.business_id, "TIA-OPERATIONAL", fingerprint,
            severity, reason_code, instant):
            raise IncidentWorkflowError("Source identity conflicts with an existing active incident")
        return incident, created

    def get(self, context, incident_id: str, *, scope: Scope):
        trusted=self._trusted(context,scope,"operations.incident.read")
        return self.registry.get(incident_id,business_id=scope.business_id)

    def list_active(self, context, *, scope: Scope, limit: int = 100):
        """List active incidents through the trusted, exact-Business read boundary."""
        self._trusted(context, scope, "operations.incident.read")
        return self.registry.list_active(
            business_id=scope.business_id,
            limit=limit,
        )

    def transition(self, context, incident_id: str, *, scope: Scope,
                   target: IncidentStatus, reason_code: str):
        if target not in self.PERMISSIONS:
            raise ValueError("Unsupported incident lifecycle transition")
        trusted=self._trusted(context,scope,self.PERMISSIONS[target])
        if not isinstance(reason_code,str) or not reason_code.strip():
            raise ValueError("A reason code is required")
        instant=datetime.fromisoformat(self.clock().replace("Z","+00:00"))
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("Incident workflow clock must be timezone-aware")
        return self.registry.transition(
            incident_id,business_id=scope.business_id,target=target,
            actor_id=trusted.principal.employee_id,reason_code=reason_code,
            occurred_at=instant.astimezone(timezone.utc),
        )

    def _trusted(self, context, scope, permission):
        if not isinstance(context,TrustedRequestContext) or not isinstance(scope,Scope) or not scope.business_id:
            raise IncidentWorkflowError("Trusted context and exact Business scope are required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext):
            raise IncidentWorkflowError("Trusted identity verification failed")
        self.authorizer.require_scope(trusted.principal.employee_id,permission,scope)
        return trusted
