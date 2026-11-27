"""Provider-neutral in-process health and metric primitives."""
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import StrEnum
import re
import math
from threading import RLock
from datetime import timedelta
from typing import Mapping

class HealthState(StrEnum):
    HEALTHY="HEALTHY"; DEGRADED="DEGRADED"; UNHEALTHY="UNHEALTHY"; UNKNOWN="UNKNOWN"

@dataclass(frozen=True, slots=True)
class HealthCheck:
    service_id: str
    state: HealthState
    critical: bool
    checked_at: datetime
    latency_ms: float|None=None
    reason_code: str|None=None

@dataclass(frozen=True, slots=True)
class HealthSnapshot:
    state: HealthState
    ready: bool
    checks: tuple[HealthCheck,...]

class HealthRegistry:
    """Stores only latest service state and bounded reason codes; no free-form payloads."""
    _reason=re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
    def __init__(self): self._checks={}; self._lock=RLock()
    def record(self,service_id: str,state: HealthState,*,critical=True,checked_at=None,latency_ms=None,reason_code=None):
        if not service_id or len(service_id)>128: raise ValueError("invalid service_id")
        if not isinstance(state,HealthState): raise ValueError("state must be a HealthState")
        if not isinstance(critical,bool): raise ValueError("critical must be boolean")
        if latency_ms is not None and (isinstance(latency_ms,bool) or not isinstance(latency_ms,(int,float)) or not math.isfinite(latency_ms) or latency_ms<0): raise ValueError("latency_ms must be finite and non-negative")
        if reason_code is not None and not self._reason.fullmatch(reason_code): raise ValueError("reason_code must be a bounded code, not free text")
        timestamp=checked_at or datetime.now(timezone.utc)
        if timestamp.tzinfo is None or timestamp.utcoffset() is None: raise ValueError("checked_at must be timezone-aware")
        check=HealthCheck(service_id,state,critical,timestamp.astimezone(timezone.utc),latency_ms,reason_code)
        with self._lock: self._checks[service_id]=check
        return check
    def snapshot(self, *, max_age_seconds: float | None = None, now: datetime | None = None) -> HealthSnapshot:
        if max_age_seconds is not None and (isinstance(max_age_seconds,bool) or not isinstance(max_age_seconds,(int,float)) or not math.isfinite(max_age_seconds) or max_age_seconds < 0):
            raise ValueError("max_age_seconds must be finite and non-negative")
        instant=now or datetime.now(timezone.utc)
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("now must be timezone-aware")
        instant=instant.astimezone(timezone.utc)
        with self._lock: stored=tuple(sorted(self._checks.values(),key=lambda item:item.service_id))
        checks=tuple(
            replace(item,state=HealthState.UNKNOWN,reason_code="STALE_HEALTH_CHECK")
            if max_age_seconds is not None and (instant-item.checked_at).total_seconds()>max_age_seconds
            else item
            for item in stored
        )
        critical=[item for item in checks if item.critical]
        if any(item.state==HealthState.UNHEALTHY for item in critical): state=HealthState.UNHEALTHY
        elif any(item.state in {HealthState.DEGRADED,HealthState.UNKNOWN} for item in critical): state=HealthState.DEGRADED
        elif any(item.state==HealthState.UNHEALTHY for item in checks): state=HealthState.DEGRADED
        elif any(item.state in {HealthState.DEGRADED,HealthState.UNKNOWN} for item in checks): state=HealthState.DEGRADED
        elif checks: state=HealthState.HEALTHY
        else: state=HealthState.UNKNOWN
        ready=bool(critical) and all(item.state==HealthState.HEALTHY for item in critical)
        return HealthSnapshot(state,ready,checks)

class MetricRegistry:
    """Low-cardinality in-process metrics; never accepts arbitrary customer identifiers."""
    _name=re.compile(r"^[a-z][a-z0-9_.]{0,95}$")
    _label_key=re.compile(r"^(service|operation|outcome|provider|status)$")
    _label_value=re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
    def __init__(self): self._counters={}; self._gauges={}; self._observations={}; self._lock=RLock()
    @classmethod
    def _key(cls,name,labels):
        if not cls._name.fullmatch(name): raise ValueError("invalid metric name")
        normalized=[]
        for key,value in sorted((labels or {}).items()):
            if not cls._label_key.fullmatch(key) or not cls._label_value.fullmatch(str(value)): raise ValueError("metric label is not in the bounded allowlist")
            normalized.append((key,str(value)))
        return name,tuple(normalized)
    def increment(self,name,amount=1,*,labels=None):
        if isinstance(amount,bool) or not isinstance(amount,int) or amount<1: raise ValueError("counter increment must be a positive integer")
        key=self._key(name,labels)
        with self._lock: self._counters[key]=self._counters.get(key,0)+amount
        return self._counters[key]
    def set_gauge(self,name,value,*,labels=None):
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value): raise ValueError("gauge must be a finite number")
        key=self._key(name,labels)
        with self._lock: self._gauges[key]=float(value)
        return float(value)
    def observe(self,name,value,*,labels=None):
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<0: raise ValueError("observation must be a finite non-negative number")
        key=self._key(name,labels)
        with self._lock:
            current=self._observations.get(key,[0,0.0,None,None])
            current[0]+=1; current[1]+=float(value); current[2]=float(value) if current[2] is None else min(current[2],float(value)); current[3]=float(value) if current[3] is None else max(current[3],float(value))
            self._observations[key]=current
            return {"count":current[0],"sum":current[1],"min":current[2],"max":current[3]}
    def snapshot(self):
        with self._lock:
            return {"counters":dict(self._counters),"gauges":dict(self._gauges),"observations":{key:{"count":v[0],"sum":v[1],"min":v[2],"max":v[3]} for key,v in self._observations.items()}}
