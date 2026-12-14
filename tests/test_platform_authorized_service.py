import unittest
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime,timezone
from ai_group_platform.authorized_service import AuthorizedPlatformCommandService
from ai_group_platform.events import EventEnvelope
from ai_group_platform.scheduler import RecurringSchedule,MisfirePolicy
from group_foundation.errors import AccessDeniedError
from group_foundation.application import FoundationApplication

@dataclass
class Principal:
    employee_id: str
@dataclass
class Context:
    principal: Principal

class Guard:
    def __init__(self,context): self.context=context; self.bound=0
    @contextmanager
    def bind(self,request):
        self.bound+=1
        yield self.context

class Foundation(FoundationApplication):
    def __init__(self, deny=False):
        super().__init__()
        self.calls=[]
        self.deny=deny
    def check_business_access_as(self, context, *, permission, business_id):
        self.calls.append((context.principal.employee_id, permission, business_id))
        if self.deny: raise AccessDeniedError("denied by access policy")

class Runtime:
    def __init__(self): self.published=[]; self.scheduler=self; self.outbox=self; self.dead_letter_queries=[]
    def publish(self,envelope,**kwargs): self.published.append((envelope,kwargs)); return True
    def create(self,schedule): self.created=schedule; return "created"
    def list_dead_letters(self,**kwargs): self.dead_letter_queries.append(kwargs); return ("metadata-only",)

class AuthorizedPlatformCommandServiceTests(unittest.TestCase):
    def setUp(self):
        self.guard=Guard(Context(Principal("EMP-001")))
        self.foundation=Foundation()
        self.runtime=Runtime()
        self.service=AuthorizedPlatformCommandService(self.runtime,self.guard,self.foundation)
        self.request=type("Request",(),{"actor_id":"ATTACKER-CONTROLLED"})()
    def test_constructor_rejects_a_raw_access_controller(self):
        with self.assertRaises(TypeError):
            AuthorizedPlatformCommandService(self.runtime, self.guard, object())

    def test_publish_derives_actor_and_authorizes_exact_business_scope(self):
        event=EventEnvelope("trade.opportunity.created","BUS-001",{"id":"OP-1"},"corr-1")
        self.assertTrue(self.service.publish_event(self.request,event,idempotency_key="create:OP-1"))
        self.assertEqual(self.foundation.calls,[("EMP-001","platform.event.publish","BUS-001")])
        self.assertEqual(self.runtime.published[0][0],event)
        self.assertEqual(self.guard.bound,1)
    def test_schedule_creation_requires_business_scoped_permission(self):
        schedule=RecurringSchedule("SCH-001","BUS-002","trade.opportunity.created",{"id":"OP-2"},"corr-2",3600,datetime(2026,11,27,tzinfo=timezone.utc),misfire_policy=MisfirePolicy.COALESCE)
        self.assertEqual(self.service.create_schedule(self.request,schedule),"created")
        self.assertEqual(self.foundation.calls,[("EMP-001","platform.schedule.manage","BUS-002")])
        self.assertIs(self.runtime.created,schedule)
    def test_denied_permission_prevents_runtime_side_effect(self):
        self.foundation.deny=True
        event=EventEnvelope("trade.opportunity.created","BUS-003",{"id":"OP-3"},"corr-3")
        with self.assertRaises(AccessDeniedError):
            self.service.publish_event(self.request,event,idempotency_key="denied")
        self.assertEqual(self.runtime.published,[])
    def test_dead_letter_read_is_authorized_and_filtered_to_exact_business(self):
        result=self.service.list_dead_letters(self.request,"BUS-005",limit=20)
        self.assertEqual(result,("metadata-only",))
        self.assertEqual(self.foundation.calls,[("EMP-001","platform.dead_letter.read","BUS-005")])
        self.assertEqual(self.runtime.dead_letter_queries,[{"limit":20,"business_id":"BUS-005"}])

    def test_denied_dead_letter_read_never_queries_outbox(self):
        self.foundation.deny=True
        with self.assertRaises(AccessDeniedError):
            self.service.list_dead_letters(self.request,"BUS-006")
        self.assertEqual(self.runtime.dead_letter_queries,[])

    def test_dead_letter_limit_is_bounded(self):
        with self.assertRaises(ValueError):
            self.service.list_dead_letters(self.request,"BUS-007",limit=501)
        self.assertEqual(self.guard.bound,0)

    def test_actor_identity_is_not_accepted_from_request_input(self):
        event=EventEnvelope("trade.opportunity.created","BUS-004",{"id":"OP-4"},"corr-4")
        self.service.publish_event(self.request,event,idempotency_key="trusted-actor")
        self.assertNotEqual(self.foundation.calls[0][0],self.request.actor_id)
    def test_invalid_commands_are_rejected_before_binding(self):
        with self.assertRaises(TypeError): self.service.publish_event(self.request,object(),idempotency_key="bad")
        with self.assertRaises(TypeError): self.service.create_schedule(self.request,object())
        self.assertEqual(self.guard.bound,0)

if __name__=="__main__": unittest.main()
