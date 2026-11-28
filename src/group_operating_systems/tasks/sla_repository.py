"""SQLite repository for SLA profiles and task SLA records."""
from __future__ import annotations
import json,sqlite3
from dataclasses import asdict
from group_foundation.models import Scope
from .sla_models import SLAProfile,TaskSLARecord,SLAStatus


class SLARepositoryError(RuntimeError): pass
class SLARecordConflict(SLARepositoryError): pass
class SLARecordNotFound(SLARepositoryError): pass


class SQLiteSLARepository:
    def __init__(self,connection:sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_sla_profiles (
            profile_id TEXT PRIMARY KEY, group_id TEXT NOT NULL, company_id TEXT, business_id TEXT,
            service_id TEXT NOT NULL, priority TEXT NOT NULL, record_json TEXT NOT NULL,
            UNIQUE(group_id,company_id,business_id,service_id,priority))""")
        connection.execute("""CREATE TABLE IF NOT EXISTS group_task_sla_records (
            sla_id TEXT PRIMARY KEY, task_id TEXT NOT NULL UNIQUE, group_id TEXT NOT NULL,
            company_id TEXT, business_id TEXT, service_id TEXT NOT NULL, status TEXT NOT NULL,
            version INTEGER NOT NULL, record_json TEXT NOT NULL)""")

    @staticmethod
    def _scope(scope): return {"group_id":scope.group_id,"company_id":scope.company_id,"business_id":scope.business_id}

    def create_profile(self,profile:SLAProfile):
        duplicate=self.connection.execute("""SELECT 1 FROM group_sla_profiles WHERE group_id=?
            AND company_id IS ? AND business_id IS ? AND service_id=? AND priority=? LIMIT 1""",
            (profile.scope.group_id,profile.scope.company_id,profile.scope.business_id,
             profile.service_id,profile.priority)).fetchone()
        if duplicate: raise SLARecordConflict("An SLA profile already exists for this service/priority/scope")
        data=asdict(profile); data["scope"]=self._scope(profile.scope)
        raw=json.dumps(data,sort_keys=True,separators=(",",":"))
        try:
            self.connection.execute("INSERT INTO group_sla_profiles VALUES (?,?,?,?,?,?,?)",
                (profile.profile_id,profile.scope.group_id,profile.scope.company_id,profile.scope.business_id,
                 profile.service_id,profile.priority,raw))
        except sqlite3.IntegrityError as exc: raise SLARecordConflict(profile.profile_id) from exc
        return profile

    def get_profile(self,scope,service_id,priority):
        row=self.connection.execute("""SELECT record_json FROM group_sla_profiles WHERE group_id=?
            AND company_id IS ? AND business_id IS ? AND service_id=? AND priority=?""",
            (scope.group_id,scope.company_id,scope.business_id,service_id,priority)).fetchone()
        if row is None: raise SLARecordNotFound(service_id+":"+priority)
        d=json.loads(row[0]); s=d["scope"]; d["scope"]=Scope(s["group_id"],company_id=s.get("company_id"),business_id=s.get("business_id"))
        return SLAProfile(**d)

    def create_record(self,record:TaskSLARecord):
        d=asdict(record); d["scope"]=self._scope(record.scope); d["status"]=record.status.value
        raw=json.dumps(d,sort_keys=True,separators=(",",":"))
        try:
            self.connection.execute("INSERT INTO group_task_sla_records VALUES (?,?,?,?,?,?,?,?,?)",
                (record.sla_id,record.task_id,record.scope.group_id,record.scope.company_id,
                 record.scope.business_id,record.service_id,record.status.value,record.version,raw))
        except sqlite3.IntegrityError as exc: raise SLARecordConflict(record.task_id) from exc
        return record

    def get_record(self,sla_id):
        row=self.connection.execute("SELECT record_json FROM group_task_sla_records WHERE sla_id=?",(sla_id,)).fetchone()
        if row is None: raise SLARecordNotFound(sla_id)
        return self._record_from(row[0])

    @staticmethod
    def _record_from(raw):
        d=json.loads(raw); s=d["scope"]; d["scope"]=Scope(s["group_id"],company_id=s.get("company_id"),business_id=s.get("business_id"))
        d["status"]=SLAStatus(d["status"]); d["evidence_refs"]=tuple(d["evidence_refs"])
        return TaskSLARecord(**d)

    def save_record(self,record,*,expected_version):
        prior=self.get_record(record.sla_id)
        if any(getattr(prior,k)!=getattr(record,k) for k in ("task_id","scope","service_id","priority","started_at","due_at","escalation_at")):
            raise SLARecordConflict("SLA identity, scope and target are immutable")
        if record.version!=expected_version+1: raise ValueError("Version must increment exactly once")
        d=asdict(record); d["scope"]=self._scope(record.scope); d["status"]=record.status.value
        raw=json.dumps(d,sort_keys=True,separators=(",",":"))
        cur=self.connection.execute("""UPDATE group_task_sla_records SET status=?,version=?,record_json=?
            WHERE sla_id=? AND version=?""",(record.status.value,record.version,raw,record.sla_id,expected_version))
        if cur.rowcount!=1: raise SLARecordConflict(record.sla_id)
        return record

    def list_due_for_service(self,scope,service_id,*,as_of,limit=500):
        """Return open SLA records whose target or escalation time has arrived."""
        rows=self.connection.execute("""SELECT record_json FROM group_task_sla_records
            WHERE group_id=? AND company_id IS ? AND business_id IS ? AND service_id=?
            AND status IN (?,?) ORDER BY sla_id LIMIT ?""",
            (scope.group_id,scope.company_id,scope.business_id,service_id,
             SLAStatus.ON_TRACK.value,SLAStatus.BREACHED.value,limit)).fetchall()
        cutoff=__import__("datetime").datetime.fromisoformat(as_of.replace("Z","+00:00"))
        records=tuple(self._record_from(x[0]) for x in rows)
        from datetime import timedelta
        return tuple(record for record in records if
            __import__("datetime").datetime.fromisoformat(record.due_at.replace("Z","+00:00")) + timedelta(minutes=record.paused_minutes)<=cutoff
            or __import__("datetime").datetime.fromisoformat(record.escalation_at.replace("Z","+00:00")) + timedelta(minutes=record.paused_minutes)<=cutoff)

    def list_for_service(self,scope,service_id,*,period_start,period_end,limit=500):
        rows=self.connection.execute("""SELECT record_json FROM group_task_sla_records
            WHERE group_id=? AND company_id IS ? AND business_id IS ? AND service_id=?
            ORDER BY sla_id LIMIT ?""",(scope.group_id,scope.company_id,scope.business_id,service_id,limit)).fetchall()
        records=tuple(self._record_from(x[0]) for x in rows)
        return tuple(x for x in records if period_start<=x.started_at[:10]<=period_end)
