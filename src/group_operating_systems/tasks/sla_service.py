"""Owner-approved SLA profiles, task tracking and evidence-backed reports."""
from __future__ import annotations
from dataclasses import replace
from datetime import datetime,timedelta
from decimal import Decimal
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from .sla_models import SLAProfile,TaskSLARecord,SLAReport,SLAStatus
from .sla_repository import SQLiteSLARepository,SLARecordNotFound
from ai_group_platform.events import EventEnvelope, SQLiteEventOutbox


class SLAServiceError(RuntimeError): pass


class TaskSLAApplicationService:
    def __init__(self,*,context_verifier,authorizer,approval_verifier,task_verifier,evidence_verifier,
                 repository:SQLiteSLARepository,audit_sink,transaction_context:Callable[[],object],
                 permission_refs:dict[str,str],clock:Callable[[],str],
                 event_outbox:SQLiteEventOutbox|None=None):
        required={"sla.profile.create","sla.task.start","sla.task.breach","sla.task.complete","sla.report.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact SLA permission references are required")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.approval_verifier=approval_verifier; self.task_verifier=task_verifier; self.evidence_verifier=evidence_verifier
        self.repository=repository; self.audit_sink=audit_sink
        if event_outbox is not None and event_outbox.db is not repository.connection:
            raise ValueError("SLA repository and event outbox must share one connection")
        self.event_outbox=event_outbox
        self.transaction_context=transaction_context; self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self,context):
        if not isinstance(context,TrustedRequestContext): raise SLAServiceError("Trusted context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise SLAServiceError("Invalid trusted context")
        return trusted

    def _authorize(self,trusted,key,scope):
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs[key],scope)

    def _audit(self,trusted,record,action,correlation_id):
        self.audit_sink.record_sla_event(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=record.scope,sla_id=record.sla_id,
            task_id=record.task_id,status=record.status.value,version=record.version,
            action=action,correlation_id=correlation_id)

    def create_profile(self,context,profile:SLAProfile,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"sla.profile.create",profile.scope)
        if profile.created_by!=trusted.principal.employee_id:
            raise SLAServiceError("SLA profile creator must match authenticated actor")
        if not self.approval_verifier.verify_approved_request(profile.approval_ref,
            task_id=profile.profile_id,scope=profile.scope):
            raise SLAServiceError("Owner approval is required for SLA targets")
        with self.transaction_context():
            saved=self.repository.create_profile(profile)
            self.audit_sink.record_sla_profile_event(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=profile.scope,
                profile_id=profile.profile_id,service_id=profile.service_id,
                action="sla.profile.created",correlation_id=correlation_id)
        return saved

    def start_task(self,context,*,sla_id,task_id,service_id,priority,scope,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"sla.task.start",scope)
        try:
            profile=self.repository.get_profile(scope,service_id,priority)
        except SLARecordNotFound as exc:
            raise SLAServiceError("No approved SLA profile exists for this service, priority and scope") from exc
        if not self.task_verifier.verify_active_task(task_id,service_id=service_id,scope=scope):
            raise SLAServiceError("Task is not active in the requested service/scope")
        now=datetime.fromisoformat(self.clock().replace("Z","+00:00"))
        if now.tzinfo is None: raise SLAServiceError("SLA clock must be timezone-aware")
        due=now+timedelta(minutes=profile.target_minutes)
        escalation=now+timedelta(minutes=profile.escalation_minutes)
        record=TaskSLARecord(sla_id,task_id,scope,service_id,priority,now.isoformat(),
            due.isoformat(),escalation.isoformat())
        with self.transaction_context():
            saved=self.repository.create_record(record)
            self._audit(trusted,saved,"sla.started",correlation_id)
        return saved

    def mark_breached(self,context,sla_id,*,evidence_ref,correlation_id):
        trusted=self._trusted(context); record=self.repository.get_record(sla_id)
        self._authorize(trusted,"sla.task.breach",record.scope)
        now=datetime.fromisoformat(self.clock().replace("Z","+00:00"))
        due=datetime.fromisoformat(record.due_at.replace("Z","+00:00"))+timedelta(minutes=record.paused_minutes)
        if record.status!=SLAStatus.ON_TRACK or now<due:
            raise SLAServiceError("SLA cannot be marked breached before its target time")
        if not self.evidence_verifier.verify_sla_breach(evidence_ref,task_id=record.task_id,scope=record.scope):
            raise SLAServiceError("SLA breach evidence is not verified")
        updated=replace(record,status=SLAStatus.BREACHED,evidence_refs=(evidence_ref,),version=record.version+1)
        with self.transaction_context():
            saved=self.repository.save_record(updated,expected_version=record.version)
            self._audit(trusted,saved,"sla.breached",correlation_id)
            if self.event_outbox is not None:
                envelope=EventEnvelope(
                    event_type="operations.sla.breach.confirmed",
                    business_id=record.scope.business_id,
                    correlation_id=correlation_id,
                    schema_version=1,
                    payload={
                        "sla_id":saved.sla_id,"task_id":saved.task_id,
                        "group_id":saved.scope.group_id,
                        "company_id":saved.scope.company_id or "",
                        "business_id":saved.scope.business_id,
                        "service_id":saved.service_id,"priority":saved.priority,
                        "evidence_refs":list(saved.evidence_refs),
                        "sla_version":saved.version,
                    })
                self.event_outbox.publish(envelope,
                    idempotency_key="sla-breach:"+saved.sla_id+":"+str(saved.version),
                    commit=False)
        return saved

    def complete_task(self,context,sla_id,*,completion_evidence_ref,correlation_id):
        trusted=self._trusted(context); record=self.repository.get_record(sla_id)
        self._authorize(trusted,"sla.task.complete",record.scope)
        if record.status not in {SLAStatus.ON_TRACK,SLAStatus.BREACHED}:
            raise SLAServiceError("SLA record is not open for completion")
        if not self.evidence_verifier.verify_task_completion(completion_evidence_ref,
            task_id=record.task_id,scope=record.scope):
            raise SLAServiceError("Task completion evidence is not verified")
        now=datetime.fromisoformat(self.clock().replace("Z","+00:00"))
        due=datetime.fromisoformat(record.due_at.replace("Z","+00:00"))+timedelta(minutes=record.paused_minutes)
        status=SLAStatus.COMPLETED_ON_TIME if now<=due else SLAStatus.COMPLETED_LATE
        updated=replace(record,status=status,completed_at=now.isoformat(),
            evidence_refs=record.evidence_refs+(completion_evidence_ref,),version=record.version+1)
        with self.transaction_context():
            saved=self.repository.save_record(updated,expected_version=record.version)
            self._audit(trusted,saved,"sla.completed",correlation_id)
        return saved

    def due_queue(self,context,scope,service_id,*,correlation_id):
        """Read-only, exact-scope queue; due items are not auto-declared breached."""
        trusted=self._trusted(context); self._authorize(trusted,"sla.report.read",scope)
        now=datetime.fromisoformat(self.clock().replace("Z","+00:00"))
        if now.tzinfo is None: raise SLAServiceError("SLA clock must be timezone-aware")
        records=self.repository.list_due_for_service(scope,service_id,as_of=now.isoformat())
        self.audit_sink.record_sla_report_read(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=scope,service_id=service_id,
            period_start=now.date().isoformat(),period_end=now.date().isoformat(),
            correlation_id=correlation_id)
        return records

    def report(self,context,scope,service_id,*,period_start,period_end,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"sla.report.read",scope)
        records=self.repository.list_for_service(scope,service_id,period_start=period_start,period_end=period_end)
        completed=[x for x in records if x.completed_at]
        minutes=[]
        for item in completed:
            start=datetime.fromisoformat(item.started_at.replace("Z","+00:00"))
            end=datetime.fromisoformat(item.completed_at.replace("Z","+00:00"))
            minutes.append(max(Decimal("0"), Decimal(str((end-start).total_seconds()/60))-Decimal(item.paused_minutes)))
        average=sum(minutes,Decimal("0"))/len(minutes) if minutes else Decimal("0")
        result=SLAReport("SLA-REPORT:"+service_id+":"+period_start+":"+period_end,scope,service_id,
            period_start,period_end,len(records),
            sum(x.status==SLAStatus.COMPLETED_ON_TIME for x in records),
            sum(x.status==SLAStatus.COMPLETED_LATE for x in records),
            sum(x.status==SLAStatus.BREACHED and not x.completed_at for x in records),
            average,tuple(x.sla_id for x in records),self.clock(),
            sum(x.status==SLAStatus.ON_TRACK and datetime.fromisoformat(x.due_at.replace("Z","+00:00"))+timedelta(minutes=x.paused_minutes)<=datetime.fromisoformat(self.clock().replace("Z","+00:00")) for x in records))
        self.audit_sink.record_sla_report_read(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=scope,service_id=service_id,
            period_start=period_start,period_end=period_end,correlation_id=correlation_id)
        return result
