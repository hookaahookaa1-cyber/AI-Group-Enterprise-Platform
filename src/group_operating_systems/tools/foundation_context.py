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
