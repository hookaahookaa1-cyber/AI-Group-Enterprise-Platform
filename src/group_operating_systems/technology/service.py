"""Technology operations, controlled change/release, incidents, backup and security workflows."""
from __future__ import annotations
from dataclasses import replace
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from .models import (
    TechnologyServiceRecord,TechStatus,ChangeRequestRecord,ChangeStatus,ReleaseRecord,ReleaseStatus,
    IncidentRecord,IncidentStatus,BackupEvidenceRecord,BackupStatus,SecurityFindingRecord,
    SecurityFindingStatus,SLOSnapshotRecord,
)
from .repository import SQLiteTechnologyRepository


class TechnologyServiceError(RuntimeError): pass


class TechnologyOperationsApplicationService:
    def __init__(self,*,context_verifier,authorizer,approval_verifier,qualified_reviewer,
                 evidence_verifier,release_verifier,backup_verifier,security_verifier,slo_verifier,
                 repository:SQLiteTechnologyRepository,audit_sink,
                 transaction_context:Callable[[],object],permission_refs:dict[str,str],
                 clock:Callable[[],str]):
        required={"service.create","service.activate","change.create","change.review","change.approve",
            "change.implement_record","change.verify","release.create","release.review","release.approve",
            "release.deployment_record","release.verify","incident.open","incident.mitigate",
            "incident.recover","incident.close","backup.record","backup.restore_record",
            "security.open","security.remediate","security.verify","security.accept_risk","slo.record",
            "technology.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact Technology permission references are required")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.approval_verifier=approval_verifier; self.qualified_reviewer=qualified_reviewer
        self.evidence_verifier=evidence_verifier; self.release_verifier=release_verifier
        self.backup_verifier=backup_verifier; self.security_verifier=security_verifier
        self.slo_verifier=slo_verifier; self.repository=repository; self.audit_sink=audit_sink
        self.transaction_context=transaction_context; self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self,context):
        if not isinstance(context,TrustedRequestContext): raise TechnologyServiceError("Trusted context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise TechnologyServiceError("Invalid trusted context")
        return trusted

    def _authorize(self,trusted,key,scope):
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs[key],scope)

    def _audit(self,trusted,record,record_type,action,correlation_id):
        if record_type=="service": record_id=record.service_id
        elif record_type=="change": record_id=record.change_id
        elif record_type=="release": record_id=record.release_id
        elif record_type=="incident": record_id=record.incident_id
        elif record_type=="backup": record_id=record.backup_id
        elif record_type=="security_finding": record_id=record.finding_id
        elif record_type=="slo": record_id=record.snapshot_id
        else: raise ValueError("Unknown technology record type")
        status=getattr(record,"status",None)
        self.audit_sink.record_technology_event(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=record.scope,record_type=record_type,
            record_id=record_id,status=status.value if status else "recorded",version=record.version,
            action=action,correlation_id=correlation_id)

    def create_service(self,context,record:TechnologyServiceRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"service.create",record.scope)
        if record.created_by!=trusted.principal.employee_id or record.status!=TechStatus.DRAFT:
            raise TechnologyServiceError("Only the authenticated technology owner may create Draft service")
        with self.transaction_context():
            saved=self.repository.create("service",record)
            self._audit(trusted,saved,"service","service.created",correlation_id)
        return saved

    def activate_service(self,context,service_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); service=self.repository.get("service",service_id)
        try:
            service.jurisdiction_context.require_determined()
        except ValueError as exc:
            raise TechnologyServiceError(str(exc)) from exc
        self._authorize(trusted,"service.activate",service.scope)
        if service.status!=TechStatus.DRAFT or not self.approval_verifier.verify_approved_request(
            approval_ref,task_id=service_id,scope=service.scope):
            raise TechnologyServiceError("Owner approval is required to activate service")
        active=replace(service,status=TechStatus.ACTIVE,approval_ref=approval_ref,version=service.version+1)
        with self.transaction_context():
            saved=self.repository.save("service",active,expected_version=service.version)
            self._audit(trusted,saved,"service","service.activated",correlation_id)
        return saved

    def create_change(self,context,change:ChangeRequestRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"change.create",change.scope)
        if change.requested_by!=trusted.principal.employee_id or change.status!=ChangeStatus.DRAFT:
            raise TechnologyServiceError("Change requester must match authenticated actor")
        service=self.repository.get("service",change.service_id)
        if service.scope!=change.scope or service.status!=TechStatus.ACTIVE:
            raise TechnologyServiceError("Change requires an active service in exact scope")
        if not self.evidence_verifier.verify_change_inputs(change.test_evidence_refs,
            change.impact_assessment_ref,change.rollback_plan_ref,change.security_review_ref,scope=change.scope):
            raise TechnologyServiceError("Change test, impact, rollback and security evidence is not verified")
        with self.transaction_context():
            saved=self.repository.create("change",change)
            self._audit(trusted,saved,"change","change.created",correlation_id)
        return saved

    def review_change(self,context,change_id,*,correlation_id):
        trusted=self._trusted(context); change=self.repository.get("change",change_id)
        self._authorize(trusted,"change.review",change.scope)
        if change.status!=ChangeStatus.DRAFT or trusted.principal.employee_id==change.requested_by:
            raise TechnologyServiceError("Change requires independent review")
        if not self.qualified_reviewer.is_change_reviewer(trusted.principal.employee_id,
            service_id=change.service_id,scope=change.scope):
            raise TechnologyServiceError("Change reviewer qualification is not verified")
        reviewed=replace(change,status=ChangeStatus.REVIEWED,reviewed_by=trusted.principal.employee_id,
            reviewed_at=self.clock(),version=change.version+1)
        with self.transaction_context():
            saved=self.repository.save("change",reviewed,expected_version=change.version)
            self._audit(trusted,saved,"change","change.reviewed",correlation_id)
        return saved

    def approve_change(self,context,change_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); change=self.repository.get("change",change_id)
        self._authorize(trusted,"change.approve",change.scope)
        if change.status!=ChangeStatus.REVIEWED or not self.approval_verifier.verify_approved_request(
            approval_ref,task_id=change_id,scope=change.scope):
            raise TechnologyServiceError("Reviewed change requires Owner approval")
        approved=replace(change,status=ChangeStatus.APPROVED,owner_approval_ref=approval_ref,
            version=change.version+1)
        with self.transaction_context():
            saved=self.repository.save("change",approved,expected_version=change.version)
            self._audit(trusted,saved,"change","change.approved",correlation_id)
        return saved

    def record_change_implementation(self,context,change_id,*,implementation_evidence_ref,correlation_id):
        trusted=self._trusted(context); change=self.repository.get("change",change_id)
        self._authorize(trusted,"change.implement_record",change.scope)
        if change.status!=ChangeStatus.APPROVED or not self.evidence_verifier.verify_change_implementation(
            implementation_evidence_ref,change_id=change_id,scope=change.scope):
            raise TechnologyServiceError("Only Owner-approved changes with verified execution evidence can be recorded")
        implemented=replace(change,status=ChangeStatus.IMPLEMENTED,
            implementation_evidence_ref=implementation_evidence_ref,version=change.version+1)
        with self.transaction_context():
            saved=self.repository.save("change",implemented,expected_version=change.version)
            self._audit(trusted,saved,"change","change.implementation_recorded",correlation_id)
        return saved

    def verify_change(self,context,change_id,*,verification_evidence_ref,correlation_id):
        trusted=self._trusted(context); change=self.repository.get("change",change_id)
        self._authorize(trusted,"change.verify",change.scope)
        if change.status!=ChangeStatus.IMPLEMENTED or trusted.principal.employee_id in {change.requested_by,change.reviewed_by}:
            raise TechnologyServiceError("Change verification requires an independent verifier")
        if not self.qualified_reviewer.is_change_reviewer(trusted.principal.employee_id,
            service_id=change.service_id,scope=change.scope) or not self.evidence_verifier.verify_change_result(
                verification_evidence_ref,change_id=change_id,scope=change.scope):
            raise TechnologyServiceError("Change outcome verification failed")
        verified=replace(change,status=ChangeStatus.VERIFIED,
            verification_evidence_ref=verification_evidence_ref,version=change.version+1)
        with self.transaction_context():
            saved=self.repository.save("change",verified,expected_version=change.version)
            self._audit(trusted,saved,"change","change.verified",correlation_id)
        return saved

    def create_release(self,context,release:ReleaseRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"release.create",release.scope)
        if release.created_by!=trusted.principal.employee_id or release.status!=ReleaseStatus.DRAFT:
            raise TechnologyServiceError("Release creator must match authenticated actor")
        service=self.repository.get("service",release.service_id)
        if service.scope!=release.scope or service.status!=TechStatus.ACTIVE:
            raise TechnologyServiceError("Release requires active service in exact scope")
        if not self.release_verifier.verify_release_artifact(release.artifact_digest,
            source_commit=release.source_commit,test_refs=release.test_evidence_refs,
            security_scan_ref=release.security_scan_ref,environment=release.environment,scope=release.scope):
            raise TechnologyServiceError("Release artifact, tests or security scan are not verified")
        with self.transaction_context():
            saved=self.repository.create("release",release)
            self._audit(trusted,saved,"release","release.created",correlation_id)
        return saved

    def review_release(self,context,release_id,*,correlation_id):
        trusted=self._trusted(context); release=self.repository.get("release",release_id)
        self._authorize(trusted,"release.review",release.scope)
        if release.status!=ReleaseStatus.DRAFT or trusted.principal.employee_id==release.created_by:
            raise TechnologyServiceError("Release requires independent review")
        if not self.qualified_reviewer.is_release_reviewer(trusted.principal.employee_id,
            service_id=release.service_id,environment=release.environment,scope=release.scope):
            raise TechnologyServiceError("Release reviewer qualification is not verified")
        reviewed=replace(release,status=ReleaseStatus.REVIEWED,reviewed_by=trusted.principal.employee_id,
            reviewed_at=self.clock(),version=release.version+1)
        with self.transaction_context():
            saved=self.repository.save("release",reviewed,expected_version=release.version)
            self._audit(trusted,saved,"release","release.reviewed",correlation_id)
        return saved

    def approve_release(self,context,release_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); release=self.repository.get("release",release_id)
        self._authorize(trusted,"release.approve",release.scope)
        if release.status!=ReleaseStatus.REVIEWED or not self.approval_verifier.verify_approved_request(
            approval_ref,task_id=release_id,scope=release.scope):
            raise TechnologyServiceError("Release requires independent review and Owner approval")
        approved=replace(release,status=ReleaseStatus.APPROVED,approval_ref=approval_ref,version=release.version+1)
        with self.transaction_context():
            saved=self.repository.save("release",approved,expected_version=release.version)
            self._audit(trusted,saved,"release","release.approved",correlation_id)
        return saved

    def record_deployment(self,context,release_id,*,deployment_evidence_ref,correlation_id):
        trusted=self._trusted(context); release=self.repository.get("release",release_id)
        self._authorize(trusted,"release.deployment_record",release.scope)
        if release.status!=ReleaseStatus.APPROVED or not self.release_verifier.verify_deployment_evidence(
            deployment_evidence_ref,release=release,scope=release.scope):
            raise TechnologyServiceError("Only approved release deployment evidence may be recorded")
        deployed=replace(release,status=ReleaseStatus.DEPLOYED,
            deployment_evidence_ref=deployment_evidence_ref,version=release.version+1)
        with self.transaction_context():
            saved=self.repository.save("release",deployed,expected_version=release.version)
            self._audit(trusted,saved,"release","release.deployment_recorded",correlation_id)
        return saved

    def verify_release(self,context,release_id,*,verification_evidence_ref,correlation_id):
        trusted=self._trusted(context); release=self.repository.get("release",release_id)
        self._authorize(trusted,"release.verify",release.scope)
        if release.status!=ReleaseStatus.DEPLOYED or trusted.principal.employee_id in {release.created_by,release.reviewed_by}:
            raise TechnologyServiceError("Post-deployment verification requires independent verifier")
        if not self.release_verifier.verify_post_deployment(verification_evidence_ref,release=release,scope=release.scope):
            raise TechnologyServiceError("Post-deployment evidence is not verified")
        verified=replace(release,status=ReleaseStatus.VERIFIED,
            verification_evidence_ref=verification_evidence_ref,version=release.version+1)
        with self.transaction_context():
            saved=self.repository.save("release",verified,expected_version=release.version)
            self._audit(trusted,saved,"release","release.verified",correlation_id)
        return saved

    def open_incident(self,context,incident:IncidentRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"incident.open",incident.scope)
        if incident.opened_by!=trusted.principal.employee_id or incident.status!=IncidentStatus.OPEN:
            raise TechnologyServiceError("Incident opener must match authenticated actor")
        service=self.repository.get("service",incident.service_id)
        if service.scope!=incident.scope:
            raise TechnologyServiceError("Incident service scope mismatch")
        with self.transaction_context():
            saved=self.repository.create("incident",incident)
            self._audit(trusted,saved,"incident","incident.opened",correlation_id)
        return saved

    def record_incident_mitigation(self,context,incident_id,*,evidence_ref,correlation_id):
        trusted=self._trusted(context); incident=self.repository.get("incident",incident_id)
        self._authorize(trusted,"incident.mitigate",incident.scope)
        if incident.status!=IncidentStatus.OPEN or not self.evidence_verifier.verify_incident_mitigation(
            evidence_ref,incident_id=incident_id,scope=incident.scope):
            raise TechnologyServiceError("Incident mitigation evidence is not verified")
        updated=replace(incident,status=IncidentStatus.MITIGATING,mitigation_evidence_ref=evidence_ref,
            version=incident.version+1)
        with self.transaction_context():
            saved=self.repository.save("incident",updated,expected_version=incident.version)
            self._audit(trusted,saved,"incident","incident.mitigation_recorded",correlation_id)
        return saved

    def record_incident_recovery(self,context,incident_id,*,evidence_ref,correlation_id):
        trusted=self._trusted(context); incident=self.repository.get("incident",incident_id)
        self._authorize(trusted,"incident.recover",incident.scope)
        if incident.status!=IncidentStatus.MITIGATING or not self.evidence_verifier.verify_incident_recovery(
            evidence_ref,incident_id=incident_id,scope=incident.scope):
            raise TechnologyServiceError("Incident recovery evidence is not verified")
        updated=replace(incident,status=IncidentStatus.RECOVERED,recovery_evidence_ref=evidence_ref,
            version=incident.version+1)
        with self.transaction_context():
            saved=self.repository.save("incident",updated,expected_version=incident.version)
            self._audit(trusted,saved,"incident","incident.recovered",correlation_id)
        return saved

    def close_incident(self,context,incident_id,*,postmortem_ref,correlation_id):
        trusted=self._trusted(context); incident=self.repository.get("incident",incident_id)
        self._authorize(trusted,"incident.close",incident.scope)
        if incident.status!=IncidentStatus.RECOVERED or not self.evidence_verifier.verify_postmortem(
            postmortem_ref,incident_id=incident_id,scope=incident.scope):
            raise TechnologyServiceError("Incident closure requires verified postmortem")
        closed=replace(incident,status=IncidentStatus.CLOSED,postmortem_ref=postmortem_ref,
            version=incident.version+1)
        with self.transaction_context():
            saved=self.repository.save("incident",closed,expected_version=incident.version)
            self._audit(trusted,saved,"incident","incident.closed",correlation_id)
        return saved

    def record_backup(self,context,backup:BackupEvidenceRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"backup.record",backup.scope)
        service=self.repository.get("service",backup.service_id)
        if service.scope!=backup.scope:
            raise TechnologyServiceError("Backup service scope mismatch")
        if not self.backup_verifier.verify_backup_object(backup.backup_object_ref,
            dataset_ref=backup.dataset_ref,content_hash=backup.content_hash,
            encryption_evidence_ref=backup.encryption_evidence_ref,
            key_secret_alias=backup.key_secret_alias,retention_until=backup.retention_until,scope=backup.scope):
            raise TechnologyServiceError("Backup integrity, encryption or retention evidence is not verified")
        with self.transaction_context():
            saved=self.repository.create("backup",backup)
            self._audit(trusted,saved,"backup","backup.recorded",correlation_id)
        return saved

    def record_restore_test(self,context,backup_id,*,restore_test_ref,correlation_id):
        trusted=self._trusted(context); backup=self.repository.get("backup",backup_id)
        self._authorize(trusted,"backup.restore_record",backup.scope)
        if backup.status!=BackupStatus.COMPLETED or not self.backup_verifier.verify_restore_test(
            restore_test_ref,backup=backup,scope=backup.scope):
            raise TechnologyServiceError("Backup restore test evidence is not verified")
        tested=replace(backup,status=BackupStatus.RESTORE_TESTED,restore_test_ref=restore_test_ref,
            version=backup.version+1)
        with self.transaction_context():
            saved=self.repository.save("backup",tested,expected_version=backup.version)
            self._audit(trusted,saved,"backup","backup.restore_tested",correlation_id)
        return saved

    def open_security_finding(self,context,finding:SecurityFindingRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"security.open",finding.scope)
        if finding.opened_by!=trusted.principal.employee_id or finding.status!=SecurityFindingStatus.OPEN:
            raise TechnologyServiceError("Security finding opener must match authenticated actor")
        if not self.security_verifier.verify_finding_source(finding.finding_source_ref,
            asset_ref=finding.asset_ref,service_id=finding.service_id,scope=finding.scope):
            raise TechnologyServiceError("Security finding source evidence is not verified")
        with self.transaction_context():
            saved=self.repository.create("security_finding",finding)
            self._audit(trusted,saved,"security_finding","security_finding.opened",correlation_id)
        return saved

    def record_security_remediation(self,context,finding_id,*,evidence_ref,correlation_id):
        trusted=self._trusted(context); finding=self.repository.get("security_finding",finding_id)
        self._authorize(trusted,"security.remediate",finding.scope)
        if finding.status not in {SecurityFindingStatus.OPEN,SecurityFindingStatus.IN_PROGRESS} or not self.security_verifier.verify_remediation(
            evidence_ref,finding=finding,scope=finding.scope):
            raise TechnologyServiceError("Security remediation evidence is not verified")
        updated=replace(finding,status=SecurityFindingStatus.REMEDIATED,
            remediation_evidence_ref=evidence_ref,remediated_by=trusted.principal.employee_id,version=finding.version+1)
        with self.transaction_context():
            saved=self.repository.save("security_finding",updated,expected_version=finding.version)
            self._audit(trusted,saved,"security_finding","security_finding.remediated",correlation_id)
        return saved

    def verify_security_finding(self,context,finding_id,*,correlation_id):
        trusted=self._trusted(context); finding=self.repository.get("security_finding",finding_id)
        self._authorize(trusted,"security.verify",finding.scope)
        if finding.status!=SecurityFindingStatus.REMEDIATED or trusted.principal.employee_id in {finding.opened_by,finding.remediated_by}:
            raise TechnologyServiceError("Security remediation requires independent verification")
        if not self.security_verifier.verify_remediation_effectiveness(
            finding.remediation_evidence_ref,finding=finding,scope=finding.scope):
            raise TechnologyServiceError("Security remediation effectiveness is not verified")
        verified=replace(finding,status=SecurityFindingStatus.VERIFIED,
            verified_by=trusted.principal.employee_id,verified_at=self.clock(),version=finding.version+1)
        with self.transaction_context():
            saved=self.repository.save("security_finding",verified,expected_version=finding.version)
            self._audit(trusted,saved,"security_finding","security_finding.verified",correlation_id)
        return saved

    def accept_security_risk(self,context,finding_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); finding=self.repository.get("security_finding",finding_id)
        self._authorize(trusted,"security.accept_risk",finding.scope)
        if finding.status not in {SecurityFindingStatus.OPEN,SecurityFindingStatus.IN_PROGRESS,SecurityFindingStatus.REMEDIATED}:
            raise TechnologyServiceError("Only unresolved security findings may be accepted as risk")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=finding_id,scope=finding.scope):
            raise TechnologyServiceError("Security risk acceptance requires explicit Owner approval")
        accepted=replace(finding,status=SecurityFindingStatus.ACCEPTED_RISK,
            owner_risk_acceptance_ref=approval_ref,version=finding.version+1)
        with self.transaction_context():
            saved=self.repository.save("security_finding",accepted,expected_version=finding.version)
            self._audit(trusted,saved,"security_finding","security_risk.accepted",correlation_id)
        return saved

    def record_slo(self,context,snapshot:SLOSnapshotRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"slo.record",snapshot.scope)
        service=self.repository.get("service",snapshot.service_id)
        if service.scope!=snapshot.scope or service.status==TechStatus.DECOMMISSIONED:
            raise TechnologyServiceError("SLO snapshot service is unavailable or out of scope")
        if not self.slo_verifier.verify_slo_sources(snapshot.source_evidence_refs,
            service_id=snapshot.service_id,period_start=snapshot.period_start,
            period_end=snapshot.period_end,scope=snapshot.scope):
            raise TechnologyServiceError("SLO source evidence is not verified")
        with self.transaction_context():
            saved=self.repository.create("slo",snapshot)
            self._audit(trusted,saved,"slo","slo.recorded",correlation_id)
        return saved

    def list_service_records(self,context,record_type,scope,*,purpose,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"technology.read",scope)
        if not isinstance(purpose,str) or not purpose.strip(): raise ValueError("Technology read purpose is required")
        with self.transaction_context():
            records=self.repository.list_for_scope(record_type,scope,limit=500)
            self.audit_sink.record_technology_read(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=scope,record_type=record_type,
                result_count=len(records),purpose=purpose,correlation_id=correlation_id)
        return records
