"""Trusted, exact-scope incident lifecycle operations over the incident registry."""
from __future__ import annotations

from datetime import datetime, timezone

from ai_group_platform.incidents import IncidentStatus, SQLiteIncidentRegistry
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext


class IncidentWorkflowError(RuntimeError):
    pass


class IncidentApplicationService:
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

    def get(self, context, incident_id: str, *, scope: Scope):
        trusted=self._trusted(context,scope,"operations.incident.read")
        return self.registry.get(incident_id,business_id=scope.business_id)

    def list_active(self, context, *, scope: Scope, limit: int = 100):
        """List active incidents through the trusted, exact-Business read boundary."""
        trusted = self._trusted(context, scope, "operations.incident.read")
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
