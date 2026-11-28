"""Technology service, change, release, incident, backup and security records."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext


class TechStatus(StrEnum):
    DRAFT="draft"
    ACTIVE="active"
    MAINTENANCE="maintenance"
    DECOMMISSIONED="decommissioned"


class ChangeStatus(StrEnum):
    DRAFT="draft"
    UNDER_REVIEW="under_review"
    REVIEWED="reviewed"
    APPROVED="approved"
    IMPLEMENTED="implemented"
    VERIFIED="verified"
    ROLLED_BACK="rolled_back"
    REJECTED="rejected"


class IncidentSeverity(StrEnum):
    SEV1="sev1"
    SEV2="sev2"
    SEV3="sev3"
    SEV4="sev4"


class IncidentStatus(StrEnum):
    OPEN="open"
    MITIGATING="mitigating"
    RECOVERED="recovered"
    CLOSED="closed"


class ReleaseStatus(StrEnum):
    DRAFT="draft"
    REVIEWED="reviewed"
    APPROVED="approved"
    DEPLOYED="deployed"
    VERIFIED="verified"
    ROLLED_BACK="rolled_back"


class BackupStatus(StrEnum):
    PLANNED="planned"
    COMPLETED="completed"
    RESTORE_TESTED="restore_tested"
    FAILED="failed"


class SecurityFindingStatus(StrEnum):
    OPEN="open"
    IN_PROGRESS="in_progress"
    REMEDIATED="remediated"
    VERIFIED="verified"
    ACCEPTED_RISK="accepted_risk"


@dataclass(frozen=True,slots=True)
class TechnologyServiceRecord:
    service_id:str
    scope:Scope
    name:str
    description:str
    owner_ref:str
    criticality:str
    data_classification:str
    dependencies:tuple[str,...]
    runbook_ref:str
    rto_minutes:int
    rpo_minutes:int
    created_by:str
    created_at:str
    status:TechStatus=TechStatus.DRAFT
    approval_ref:str|None=None
    version:int=1
    jurisdiction_context: ActivityJurisdictionContext | None = None

    def __post_init__(self):
        context = self.jurisdiction_context or ActivityJurisdictionContext.egypt_default()
        if not isinstance(context, ActivityJurisdictionContext):
            raise ValueError("A valid activity jurisdiction context is required")
        object.__setattr__(self, "jurisdiction_context", context)
        for key in ("service_id","name","description","owner_ref","criticality","data_classification","runbook_ref","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.dependencies,tuple) or any(not isinstance(x,str) or not x.strip() for x in self.dependencies):
            raise ValueError("Service dependencies must be a tuple of references")
        for key in ("rto_minutes","rpo_minutes"):
            value=getattr(self,key)
            if isinstance(value,bool) or not isinstance(value,int) or value<0: raise ValueError(f"{key} must be non-negative integer")
        object.__setattr__(self,"status",TechStatus(self.status))
        if self.status==TechStatus.ACTIVE and not self.approval_ref:
            raise ValueError("Active technology service requires Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class ChangeRequestRecord:
    change_id:str
    service_id:str
    scope:Scope
    summary:str
    risk_level:str
    impact_assessment_ref:str
    rollback_plan_ref:str
    test_evidence_refs:tuple[str,...]
    security_review_ref:str
    requested_by:str
    created_at:str
    status:ChangeStatus=ChangeStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    owner_approval_ref:str|None=None
    implementation_evidence_ref:str|None=None
    verification_evidence_ref:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("change_id","service_id","summary","risk_level","impact_assessment_ref",
                    "rollback_plan_ref","security_review_ref","requested_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.test_evidence_refs,tuple) or not self.test_evidence_refs or any(not isinstance(x,str) or not x.strip() for x in self.test_evidence_refs):
            raise ValueError("Change requires test evidence references")
        object.__setattr__(self,"status",ChangeStatus(self.status))
        if self.status in {ChangeStatus.REVIEWED,ChangeStatus.APPROVED,ChangeStatus.IMPLEMENTED,ChangeStatus.VERIFIED} and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Change requires independent review")
        if self.status in {ChangeStatus.APPROVED,ChangeStatus.IMPLEMENTED,ChangeStatus.VERIFIED} and not self.owner_approval_ref:
            raise ValueError("Change implementation requires Owner approval")
        if self.status in {ChangeStatus.IMPLEMENTED,ChangeStatus.VERIFIED} and not self.implementation_evidence_ref:
            raise ValueError("Implemented change requires execution evidence")
        if self.status==ChangeStatus.VERIFIED and not self.verification_evidence_ref:
            raise ValueError("Verified change requires independent verification evidence")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class ReleaseRecord:
    release_id:str
    service_id:str
    scope:Scope
    artifact_digest:str
    source_commit:str
    version_label:str
    environment:str
    test_evidence_refs:tuple[str,...]
    security_scan_ref:str
    created_by:str
    created_at:str
    status:ReleaseStatus=ReleaseStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    approval_ref:str|None=None
    deployment_evidence_ref:str|None=None
    verification_evidence_ref:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("release_id","service_id","artifact_digest","source_commit","version_label","environment","security_scan_ref","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if len(self.artifact_digest)!=64: raise ValueError("Release artifact digest must be SHA-256 hex")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.test_evidence_refs,tuple) or not self.test_evidence_refs:
            raise ValueError("Release requires test evidence")
        object.__setattr__(self,"status",ReleaseStatus(self.status))
        if self.status in {ReleaseStatus.REVIEWED,ReleaseStatus.APPROVED,ReleaseStatus.DEPLOYED,ReleaseStatus.VERIFIED} and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Release requires independent review")
        if self.status in {ReleaseStatus.APPROVED,ReleaseStatus.DEPLOYED,ReleaseStatus.VERIFIED} and not self.approval_ref:
            raise ValueError("Release requires Owner approval")
        if self.status in {ReleaseStatus.DEPLOYED,ReleaseStatus.VERIFIED} and not self.deployment_evidence_ref:
            raise ValueError("Deployed release requires external deployment evidence")
        if self.status==ReleaseStatus.VERIFIED and not self.verification_evidence_ref:
            raise ValueError("Verified release requires post-deployment evidence")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class IncidentRecord:
    incident_id:str
    service_id:str
    scope:Scope
    severity:IncidentSeverity
    impact_summary:str
    detected_at:str
    opened_by:str
    created_at:str
    status:IncidentStatus=IncidentStatus.OPEN
    timeline_evidence_refs:tuple[str,...]=()
    mitigation_evidence_ref:str|None=None
    recovery_evidence_ref:str|None=None
    postmortem_ref:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("incident_id","service_id","impact_summary","detected_at","opened_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        object.__setattr__(self,"severity",IncidentSeverity(self.severity))
        object.__setattr__(self,"status",IncidentStatus(self.status))
        if self.status in {IncidentStatus.MITIGATING,IncidentStatus.RECOVERED,IncidentStatus.CLOSED} and not self.mitigation_evidence_ref:
            raise ValueError("Mitigating incident requires evidence")
        if self.status in {IncidentStatus.RECOVERED,IncidentStatus.CLOSED} and not self.recovery_evidence_ref:
            raise ValueError("Recovered incident requires recovery evidence")
        if self.status==IncidentStatus.CLOSED and not self.postmortem_ref:
            raise ValueError("Closed incident requires postmortem reference")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class BackupEvidenceRecord:
    backup_id:str
    service_id:str
    scope:Scope
    dataset_ref:str
    backup_object_ref:str
    content_hash:str
    encryption_evidence_ref:str
    key_secret_alias:str
    retention_until:str
    completed_at:str
    status:BackupStatus=BackupStatus.COMPLETED
    restore_test_ref:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("backup_id","service_id","dataset_ref","backup_object_ref","content_hash",
                    "encryption_evidence_ref","key_secret_alias","retention_until","completed_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if len(self.content_hash)<32: raise ValueError("Backup hash is too short")
        if not self.key_secret_alias.startswith("secret://"): raise ValueError("Only a secret alias may be stored, never key material")
        object.__setattr__(self,"status",BackupStatus(self.status))
        if self.status==BackupStatus.RESTORE_TESTED and not self.restore_test_ref:
            raise ValueError("Restore-tested backup requires restore evidence")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class SecurityFindingRecord:
    finding_id:str
    service_id:str
    asset_ref:str
    scope:Scope
    severity:str
    finding_source_ref:str
    description:str
    remediation_plan_ref:str
    opened_by:str
    created_at:str
    status:SecurityFindingStatus=SecurityFindingStatus.OPEN
    remediation_evidence_ref:str|None=None
    remediated_by:str|None=None
    verified_by:str|None=None
    verified_at:str|None=None
    owner_risk_acceptance_ref:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("finding_id","service_id","asset_ref","severity","finding_source_ref",
                    "description","remediation_plan_ref","opened_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        object.__setattr__(self,"status",SecurityFindingStatus(self.status))
        if self.status in {SecurityFindingStatus.REMEDIATED,SecurityFindingStatus.VERIFIED} and not self.remediation_evidence_ref:
            raise ValueError("Remediated finding requires evidence")
        if self.status==SecurityFindingStatus.VERIFIED and not all((self.verified_by,self.verified_at,self.remediated_by)):
            raise ValueError("Verified finding requires independent remediation verification")
        if self.status==SecurityFindingStatus.VERIFIED and self.verified_by in {self.opened_by,self.remediated_by}:
            raise ValueError("Security finding verifier must be independent")
        if self.status==SecurityFindingStatus.ACCEPTED_RISK and not self.owner_risk_acceptance_ref:
            raise ValueError("Risk acceptance requires explicit Owner evidence")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class SLOSnapshotRecord:
    snapshot_id:str
    service_id:str
    scope:Scope
    period_start:str
    period_end:str
    availability_percent:Decimal
    latency_p95_ms:Decimal
    error_rate_percent:Decimal
    source_evidence_refs:tuple[str,...]
    recorded_at:str
    version:int=1

    def __post_init__(self):
        for key in ("snapshot_id","service_id","period_start","period_end","recorded_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        for key in ("availability_percent","latency_p95_ms","error_rate_percent"):
            value=getattr(self,key)
            if not isinstance(value,Decimal) or not value.is_finite() or value<0: raise ValueError(f"{key} must be non-negative Decimal")
        if self.availability_percent>Decimal("100") or self.error_rate_percent>Decimal("100"):
            raise ValueError("SLO percentages cannot exceed 100")
        if not isinstance(self.source_evidence_refs,tuple) or not self.source_evidence_refs:
            raise ValueError("SLO metrics require source evidence")
        if self.period_end<self.period_start: raise ValueError("SLO period is invalid")
        if self.version<1: raise ValueError("Version must be positive")
