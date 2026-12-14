"""Business-scoped command facade for provider-neutral platform operations."""
from .events import EventEnvelope
from .scheduler import RecurringSchedule
from group_foundation.application import FoundationApplication
from datetime import datetime, timezone

class AuthorizedPlatformCommandService:
    """Requires a verified request context and active business permission per command.

    The transport adapter must authenticate through RequestAuthenticationGuard.
    Actor IDs are derived only from the bound trusted principal; they are never
    accepted as command arguments. Permissions must already exist in the
    Foundation catalogue and have active assignment, role mapping and grant.
    """
    EVENT_PUBLISH_PERMISSION = "platform.event.publish"
    SCHEDULE_MANAGE_PERMISSION = "platform.schedule.manage"
    DEAD_LETTER_READ_PERMISSION = "platform.dead_letter.read"
    SCHEDULE_AUDIT_READ_PERMISSION = "platform.schedule.audit.read"

    def __init__(self, runtime, request_guard, foundation_application: FoundationApplication, *, clock=None):
        if runtime is None or request_guard is None:
            raise ValueError("runtime and request guard are required")
        if not isinstance(foundation_application, FoundationApplication):
            raise TypeError("a FoundationApplication authorization boundary is required")
        self.runtime=runtime
        self.request_guard=request_guard
        self.foundation=foundation_application
        self.clock=clock or (lambda: datetime.now(timezone.utc))

    def publish_event(self, request, envelope: EventEnvelope, *, idempotency_key: str, available_at=None):
        if not isinstance(envelope,EventEnvelope):
            raise TypeError("an EventEnvelope is required")
        with self.request_guard.bind(request) as context:
            self.foundation.check_business_access_as(
                context, permission=self.EVENT_PUBLISH_PERMISSION,
                business_id=envelope.business_id,
            )
            return self.runtime.publish(envelope,idempotency_key=idempotency_key,available_at=available_at)

    def create_schedule(self, request, schedule: RecurringSchedule):
        if not isinstance(schedule,RecurringSchedule):
            raise TypeError("a RecurringSchedule is required")
        with self.request_guard.bind(request) as context:
            self.foundation.check_business_access_as(
                context, permission=self.SCHEDULE_MANAGE_PERMISSION,
                business_id=schedule.business_id,
            )
            return self.runtime.scheduler.create(schedule)

    def set_schedule_enabled(self, request, schedule_id: str, business_id: str, *, enabled: bool, reason_code: str, idempotency_key: str):
        """Enable or disable one schedule after trusted, exact-Business authorization.

        The store update includes both schedule_id and business_id in the same
        statement, so a caller cannot authorize against one Business and mutate
        a schedule belonging to another. The access controller records the
        authorization decision; the transport must supply a verified request.
        """
        if not isinstance(schedule_id, str) or not schedule_id.strip():
            raise ValueError("schedule_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be boolean")
        if not isinstance(reason_code, str) or not reason_code.strip():
            raise ValueError("reason_code is required")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key is required")
        with self.request_guard.bind(request) as context:
            actor_id=context.principal.employee_id
            self.foundation.check_business_access_as(
                context, permission=self.SCHEDULE_MANAGE_PERMISSION,
                business_id=business_id,
            )
            return self.runtime.scheduler.set_enabled_for_business(
                schedule_id, business_id, enabled, actor_id=actor_id,
                reason_code=reason_code, idempotency_key=idempotency_key,
                occurred_at=self.clock(),
            )

    def get_schedule_status(self, request, schedule_id: str, business_id: str):
        """Read current schedule metadata after exact-Business audit-read authorization."""
        if not isinstance(schedule_id, str) or not schedule_id.strip():
            raise ValueError("schedule_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        with self.request_guard.bind(request) as context:
            self.foundation.check_business_access_as(
                context, permission=self.SCHEDULE_AUDIT_READ_PERMISSION,
                business_id=business_id,
            )
            return self.runtime.scheduler.get_schedule_status(schedule_id, business_id)

    def list_schedule_control_history(self, request, schedule_id: str, business_id: str, *, limit: int = 50):
        """Read bounded schedule-control metadata after exact-Business authorization."""
        if not isinstance(schedule_id, str) or not schedule_id.strip():
            raise ValueError("schedule_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise ValueError("schedule control history limit must be between 1 and 100")
        with self.request_guard.bind(request) as context:
            actor_id=context.principal.employee_id
            self.foundation.check_business_access_as(
                context, permission=self.SCHEDULE_AUDIT_READ_PERMISSION,
                business_id=business_id,
            )
            return self.runtime.scheduler.list_control_actions(
                schedule_id, business_id, limit=limit,
            )

    def list_dead_letters(self, request, business_id: str, *, limit: int = 100):
        """Read dead-letter metadata only within the caller's authorized business."""
        if not isinstance(business_id,str) or not business_id.strip():
            raise ValueError("business_id is required")
        if not isinstance(limit,int) or isinstance(limit,bool) or limit<1 or limit>500:
            raise ValueError("dead-letter limit must be between 1 and 500")
        with self.request_guard.bind(request) as context:
            actor_id=context.principal.employee_id
            self.foundation.check_business_access_as(
                context, permission=self.DEAD_LETTER_READ_PERMISSION,
                business_id=business_id,
            )
            return self.runtime.outbox.list_dead_letters(limit=limit,business_id=business_id)
