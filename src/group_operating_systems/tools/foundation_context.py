"""Foundation-backed verification of a previously authenticated tool context."""
from group_foundation.trusted_identity import AuthenticationError, TrustedRequestContext


class FoundationGroupToolContextVerifier:
    """Re-resolve each Broker call through the Foundation's durable session boundary.

    Initial credential verification remains the responsibility of FoundationApplication.authenticate().
    This adapter rechecks the session, expiry, revocation, external identity binding and active workforce
    identity before a Group Tool Broker call proceeds.
    """

    def __init__(self, foundation_application):
        if foundation_application is None or not callable(
            getattr(foundation_application, "resume_session", None)
        ):
            raise ValueError("A FoundationApplication with resume_session is required")
        self.foundation = foundation_application

    def verify(self, context: TrustedRequestContext) -> TrustedRequestContext:
        if not isinstance(context, TrustedRequestContext):
            raise AuthenticationError("A Foundation-issued trusted request context is required")
        if not isinstance(context.session_id, str) or not context.session_id:
            raise AuthenticationError("Trusted request context has no active Foundation session")
        try:
            refreshed = self.foundation.resume_session(context.session_id)
        except Exception as exc:
            raise AuthenticationError(
                "Foundation session is invalid, expired, revoked or no longer bound to an active identity"
            ) from exc
        if (
            not isinstance(refreshed, TrustedRequestContext)
            or refreshed.session_id != context.session_id
            or refreshed.principal != context.principal
        ):
            raise AuthenticationError("Foundation session principal does not match the supplied context")
        return refreshed


class FoundationGroupToolAuthorizer:
    """Bind Broker permission checks to the live Foundation access controller."""

    def __init__(self, foundation_application):
        access = getattr(foundation_application, "access", None)
        if access is None or not callable(getattr(access, "require_scope", None)):
            raise ValueError("A FoundationApplication with scoped access control is required")
        self.foundation = foundation_application

    def require_scope(self, actor_id: str, permission: str, scope) -> None:
        self.foundation.access.require_scope(actor_id, permission, scope)


class FoundationAuditAppendWitnessAuthorizer:
    """Revalidate a Foundation session and require an explicit audit permission per append."""

    def __init__(self, foundation_application, *, permission_ref: str):
        if not isinstance(permission_ref, str) or not permission_ref.strip():
            raise ValueError("An explicitly configured Foundation audit permission is required")
        if not callable(getattr(foundation_application, "resume_session", None)):
            raise ValueError("A FoundationApplication with resume_session is required")
        access = getattr(foundation_application, "access", None)
        if access is None or not callable(getattr(access, "require_scope", None)):
            raise ValueError("A FoundationApplication with scoped access control is required")
        self.foundation = foundation_application
        self.permission_ref = permission_ref

    def _verified_employee(self, context):
        if not isinstance(context, TrustedRequestContext) or not context.session_id:
            raise AuthenticationError("A Foundation-issued session context is required")
        try:
            refreshed = self.foundation.resume_session(context.session_id)
        except Exception as exc:
            raise AuthenticationError("Foundation session is invalid, expired or revoked") from exc
        if (
            not isinstance(refreshed, TrustedRequestContext)
            or refreshed.session_id != context.session_id
            or refreshed.principal != context.principal
        ):
            raise AuthenticationError("Foundation session principal does not match the supplied context")
        return refreshed.principal.employee_id

    def authorize(self, context, *, operation, event) -> None:
        from group_foundation.models import Scope
        if operation not in {"stage", "prepare", "finalize", "recovery"}:
            raise PermissionError("Unsupported append-witness authorization operation")
        employee_id = self._verified_employee(context)
        if (
            employee_id != event.employee_id
            or context.principal.principal_id != event.principal_id
        ):
            raise PermissionError("Audit event principal does not match the active Foundation session")
        self.foundation.access.require_scope(
            employee_id, self.permission_ref,
            Scope(event.group_id, company_id=event.company_id, business_id=event.business_id),
        )

    def authorize_envelope(self, context, *, operation, envelope) -> None:
        from group_foundation.models import Scope
        if operation != "recovery":
            raise PermissionError("Only recovery may authorize a minimized witness envelope")
        employee_id = self._verified_employee(context)
        self.foundation.access.require_scope(
            employee_id, self.permission_ref,
            Scope(
                str(envelope["group_id"]),
                company_id=envelope.get("company_id"),
                business_id=envelope.get("business_id"),
            ),
        )


class FoundationWitnessedGroupToolAuditSink:
    """Broker audit adapter that cannot write without the append-witness coordinator."""

    def __init__(self, audit_sink, coordinator, authorizer):
        from group_operating_systems.tools.audit import SQLiteGroupToolAuditSink
        from group_operating_systems.tools.audit_witness import AuditAppendWitnessCoordinator
        if not isinstance(audit_sink, SQLiteGroupToolAuditSink):
            raise TypeError("A SQLiteGroupToolAuditSink reference implementation is required")
        if not isinstance(coordinator, AuditAppendWitnessCoordinator):
            raise TypeError("An AuditAppendWitnessCoordinator is mandatory")
        if not isinstance(authorizer, FoundationAuditAppendWitnessAuthorizer):
            raise TypeError("A FoundationAuditAppendWitnessAuthorizer is mandatory")
        if coordinator.audit_sink is not audit_sink or coordinator.authorizer is not authorizer:
            raise ValueError("Coordinator, local audit sink and Foundation authorizer must be the same bound instances")
        self.audit_sink = audit_sink
        self.coordinator = coordinator
        self.authorizer = authorizer

    async def record_witnessed_attempt(
        self, *, trusted_context, principal_id, employee_id, task_id,
        correlation_id, scope, tool_ref, idempotency_key, payload_digest,
        outcome, approval_ref,
    ) -> None:
        from group_operating_systems.tools.audit import SQLiteGroupToolAuditSink
        event = self.audit_sink.prepare_attempt(
            principal_id=principal_id, employee_id=employee_id,
            task_id=task_id, correlation_id=correlation_id, scope=scope,
            tool_ref=tool_ref, idempotency_key=idempotency_key,
            payload_digest=payload_digest, outcome=outcome,
            approval_ref=approval_ref,
        )
        self.coordinator.append(trusted_context, event)


def build_foundation_group_tool_broker(
    *,
    foundation_application,
    package_binder,
    contract_validator,
    adapters,
    invocation_ledger,
    audit_connection,
    witness_store,
    audit_permission_ref: str,
    approval_verifier=None,
    audit_clock=None,
):
    """Compose a Broker whose identity, scope and every audit append are Foundation-bound.

    The caller must supply the approved catalog binder, exact-version adapters,
    invocation ledger, a durable audit connection, and an independently durable
    witness store for production. This factory grants no permission and selects
    no storage/provider; a missing or inactive audit permission fails at call time.
    """
    from group_operating_systems.tools.audit import SQLiteGroupToolAuditSink
    from group_operating_systems.tools.audit_witness import AuditAppendWitnessCoordinator
    from group_operating_systems.tools.broker import GroupToolBroker

    local_audit = SQLiteGroupToolAuditSink(audit_connection, clock=audit_clock)
    witness_authorizer = FoundationAuditAppendWitnessAuthorizer(
        foundation_application, permission_ref=audit_permission_ref,
    )
    coordinator = AuditAppendWitnessCoordinator(
        local_audit, witness_store, witness_authorizer,
    )
    witnessed_audit = FoundationWitnessedGroupToolAuditSink(
        local_audit, coordinator, witness_authorizer,
    )
    return GroupToolBroker(
        package_binder=package_binder,
        context_verifier=FoundationGroupToolContextVerifier(foundation_application),
        authorizer=FoundationGroupToolAuthorizer(foundation_application),
        contract_validator=contract_validator,
        adapters=adapters,
        invocation_ledger=invocation_ledger,
        audit_sink=witnessed_audit,
        approval_verifier=approval_verifier,
    )
