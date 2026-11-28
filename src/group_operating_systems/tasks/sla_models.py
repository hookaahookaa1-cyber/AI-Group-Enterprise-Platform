"""Service-level objective and task SLA evidence records."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope


class SLAStatus(StrEnum):
    ON_TRACK="on_track"
    PAUSED="paused"
    BREACHED="breached"
    COMPLETED_ON_TIME="completed_on_time"
    COMPLETED_LATE="completed_late"


@dataclass(frozen=True,slots=True)
class SLAProfile:
    profile_id:str
    scope:Scope
    service_id:str
    priority:str
    target_minutes:int
    escalation_minutes:int
    created_by:str
    created_at:str
    approval_ref:str
    version:int=1

    def __post_init__(self):
        for key in ("profile_id","service_id","priority","created_by","created_at","approval_ref"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        for key in ("target_minutes","escalation_minutes"):
            value=getattr(self,key)
            if isinstance(value,bool) or not isinstance(value,int) or value<1: raise ValueError(f"{key} must be positive integer")
        if self.escalation_minutes<self.target_minutes: raise ValueError("Escalation cannot precede SLA target")
        if self.version!=1: raise ValueError("New SLA profiles start at version 1")


@dataclass(frozen=True,slots=True)
class TaskSLARecord:
    sla_id:str
    task_id:str
    scope:Scope
    service_id:str
    priority:str
    started_at:str
    due_at:str
    escalation_at:str
    status:SLAStatus=SLAStatus.ON_TRACK
    paused_minutes:int=0
    completed_at:str|None=None
    evidence_refs:tuple[str,...]=()
    version:int=1

    def __post_init__(self):
        for key in ("sla_id","task_id","service_id","priority","started_at","due_at","escalation_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if isinstance(self.paused_minutes,bool) or not isinstance(self.paused_minutes,int) or self.paused_minutes<0:
            raise ValueError("paused_minutes must be non-negative integer")
        if not isinstance(self.evidence_refs,tuple) or any(not isinstance(x,str) or not x.strip() for x in self.evidence_refs):
            raise ValueError("SLA evidence refs must be non-empty strings")
        object.__setattr__(self,"status",SLAStatus(self.status))
        if self.status in {SLAStatus.COMPLETED_ON_TIME,SLAStatus.COMPLETED_LATE} and not self.completed_at:
            raise ValueError("Completed SLA requires completion timestamp")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class SLAReport:
    report_id:str
    scope:Scope
    service_id:str
    period_start:str
    period_end:str
    total_tasks:int
    completed_on_time:int
    completed_late:int
    open_breaches:int
    average_resolution_minutes:Decimal
    source_sla_ids:tuple[str,...]
    generated_at:str
    overdue_unconfirmed:int=0

    def __post_init__(self):
        for key in ("report_id","service_id","period_start","period_end","generated_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        for key in ("total_tasks","completed_on_time","completed_late","open_breaches","overdue_unconfirmed"):
            value=getattr(self,key)
            if isinstance(value,bool) or not isinstance(value,int) or value<0: raise ValueError(f"{key} must be non-negative integer")
        if self.completed_on_time+self.completed_late+self.open_breaches+self.overdue_unconfirmed>self.total_tasks:
            raise ValueError("SLA report counts exceed total tasks")
        if not isinstance(self.average_resolution_minutes,Decimal) or not self.average_resolution_minutes.is_finite() or self.average_resolution_minutes<0:
            raise ValueError("Average resolution must be a non-negative Decimal")
        if not isinstance(self.source_sla_ids,tuple) or len(self.source_sla_ids)!=self.total_tasks:
            raise ValueError("SLA report must identify every source SLA record")
