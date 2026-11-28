"""Governed learning management for human and AI workforce members."""
from __future__ import annotations
from dataclasses import replace
from decimal import Decimal
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from .models import KnowledgeStatus
from .sqlite_repository import SQLiteKnowledgeRepository
from .learning_models import (
    LearningModule,LearningAssessment,LearningPath,LearningAssignment,LearningResult,
    LearningStatus,LearningAssignmentStatus,LearnerType,
)
from .learning_repository import SQLiteLearningRepository


class LearningServiceError(RuntimeError): pass


class LearningManagementApplicationService:
    def __init__(self,*,context_verifier,authorizer,knowledge_repository:SQLiteKnowledgeRepository,
                 learner_directory,content_reviewer,approval_verifier,assessment_runner,
                 assignment_reviewer,repository:SQLiteLearningRepository,audit_sink,
                 transaction_context:Callable[[],object],permission_refs:dict[str,str],
                 clock:Callable[[],str]):
        required={"module.create","module.review","module.publish","assessment.create","assessment.review","assessment.publish",
            "path.create","path.review","path.publish","assignment.create","assignment.start",
            "assessment.evaluate","assignment.verify","learning.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact Learning permission references are required")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.knowledge_repository=knowledge_repository; self.learner_directory=learner_directory
        self.content_reviewer=content_reviewer; self.approval_verifier=approval_verifier
        self.assessment_runner=assessment_runner; self.assignment_reviewer=assignment_reviewer
        self.repository=repository; self.audit_sink=audit_sink
        self.transaction_context=transaction_context; self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self,context):
        if not isinstance(context,TrustedRequestContext): raise LearningServiceError("Trusted context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise LearningServiceError("Invalid trusted context")
        return trusted

    def _authorize(self,trusted,key,scope):
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs[key],scope)

    def _audit(self,trusted,record,record_type,action,correlation_id):
        if record_type=="module": record_id=record.module_id
        elif record_type=="assessment": record_id=record.assessment_id
        elif record_type=="path": record_id=record.path_id
        elif record_type=="assignment": record_id=record.assignment_id
        elif record_type=="result": record_id=record.result_id
        else: raise ValueError("Unknown learning record type")
        status=getattr(record,"status",None)
        self.audit_sink.record_learning_event(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=record.scope,record_type=record_type,
            record_id=record_id,status=status.value if status else "recorded",
            version=record.version,action=action,correlation_id=correlation_id)

    def create_module(self,context,module:LearningModule,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"module.create",module.scope)
        if module.owner_ref!=trusted.principal.employee_id or module.status!=LearningStatus.DRAFT:
            raise LearningServiceError("Learning module owner must create the Draft")
        for ref in module.knowledge_record_refs:
            knowledge=self.knowledge_repository.get(ref)
            if knowledge.scope!=module.scope or knowledge.status!=KnowledgeStatus.PUBLISHED:
                raise LearningServiceError("Learning module may reference only published knowledge in exact scope")
        with self.transaction_context():
            saved=self.repository.create("module",module)
            self._audit(trusted,saved,"module","module.created",correlation_id)
        return saved

    def create_assessment(self,context,assessment:LearningAssessment,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"assessment.create",assessment.scope)
        if assessment.created_by!=trusted.principal.employee_id or assessment.status!=LearningStatus.DRAFT:
            raise LearningServiceError("Only the authenticated assessment owner may create Draft assessment")
        module=self.repository.get("module",assessment.module_id)
        if module.scope!=assessment.scope:
            raise LearningServiceError("Assessment and module scope mismatch")
        with self.transaction_context():
            saved=self.repository.create("assessment",assessment)
            self._audit(trusted,saved,"assessment","assessment.created",correlation_id)
        return saved

    def review_assessment(self,context,assessment_id,*,correlation_id):
        trusted=self._trusted(context); assessment=self.repository.get("assessment",assessment_id)
        self._authorize(trusted,"assessment.review",assessment.scope)
        if assessment.status!=LearningStatus.DRAFT or trusted.principal.employee_id==assessment.created_by:
            raise LearningServiceError("Assessment requires independent review")
        if not self.content_reviewer.is_learning_reviewer(trusted.principal.employee_id,scope=assessment.scope):
            raise LearningServiceError("Assessment reviewer assignment is not verified")
        reviewed=replace(assessment,status=LearningStatus.REVIEWED,
            reviewed_by=trusted.principal.employee_id,reviewed_at=self.clock(),version=assessment.version+1)
        with self.transaction_context():
            saved=self.repository.save("assessment",reviewed,expected_version=assessment.version)
            self._audit(trusted,saved,"assessment","assessment.reviewed",correlation_id)
        return saved

    def publish_assessment(self,context,assessment_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); assessment=self.repository.get("assessment",assessment_id)
        try:
            assessment.jurisdiction_context.require_determined()
        except ValueError as exc:
            raise LearningServiceError(str(exc)) from exc
        self._authorize(trusted,"assessment.publish",assessment.scope)
        if assessment.status!=LearningStatus.REVIEWED:
            raise LearningServiceError("Only independently reviewed assessment can be published")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=assessment_id,scope=assessment.scope):
            raise LearningServiceError("Owner approval evidence is not verified for assessment publication")
        published=replace(assessment,status=LearningStatus.PUBLISHED,approval_ref=approval_ref,
            version=assessment.version+1)
        with self.transaction_context():
            saved=self.repository.save("assessment",published,expected_version=assessment.version)
            self._audit(trusted,saved,"assessment","assessment.published",correlation_id)
        return saved

    def review_module(self,context,module_id,*,assessment_ref,correlation_id):
        trusted=self._trusted(context); module=self.repository.get("module",module_id)
        self._authorize(trusted,"module.review",module.scope)
        if module.status!=LearningStatus.DRAFT or trusted.principal.employee_id==module.owner_ref:
            raise LearningServiceError("Learning module requires independent review")
        if not self.content_reviewer.is_learning_reviewer(trusted.principal.employee_id,scope=module.scope):
            raise LearningServiceError("Learning reviewer assignment is not verified")
        assessment=self.repository.get("assessment",assessment_ref)
        if assessment.module_id!=module_id or assessment.scope!=module.scope or assessment.status!=LearningStatus.PUBLISHED:
            raise LearningServiceError("Module requires a published assessment in exact scope")
        reviewed=replace(module,status=LearningStatus.REVIEWED,assessment_ref=assessment_ref,
            reviewed_by=trusted.principal.employee_id,reviewed_at=self.clock(),version=module.version+1)
        with self.transaction_context():
            saved=self.repository.save("module",reviewed,expected_version=module.version)
            self._audit(trusted,saved,"module","module.reviewed",correlation_id)
        return saved

    def publish_module(self,context,module_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); module=self.repository.get("module",module_id)
        try:
            module.jurisdiction_context.require_determined()
        except ValueError as exc:
            raise LearningServiceError(str(exc)) from exc
        self._authorize(trusted,"module.publish",module.scope)
        if module.status!=LearningStatus.REVIEWED:
            raise LearningServiceError("Only independently reviewed modules may be published")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=module_id,scope=module.scope):
            raise LearningServiceError("Owner approval evidence is not verified for module publication")
        published=replace(module,status=LearningStatus.PUBLISHED,approval_ref=approval_ref,version=module.version+1)
        with self.transaction_context():
            saved=self.repository.save("module",published,expected_version=module.version)
            self._audit(trusted,saved,"module","module.published",correlation_id)
        return saved

    def create_path(self,context,path:LearningPath,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"path.create",path.scope)
        if path.owner_ref!=trusted.principal.employee_id or path.status!=LearningStatus.DRAFT:
            raise LearningServiceError("Learning path owner must create the Draft")
        for ref in path.module_refs:
            module=self.repository.get("module",ref)
            if module.scope!=path.scope or module.status!=LearningStatus.PUBLISHED:
                raise LearningServiceError("Learning path requires published modules in exact scope")
        with self.transaction_context():
            saved=self.repository.create("path",path)
            self._audit(trusted,saved,"path","path.created",correlation_id)
        return saved

    def review_path(self,context,path_id,*,correlation_id):
        trusted=self._trusted(context); path=self.repository.get("path",path_id)
        self._authorize(trusted,"path.review",path.scope)
        if path.status!=LearningStatus.DRAFT or trusted.principal.employee_id==path.owner_ref:
            raise LearningServiceError("Learning path requires independent review")
        if not self.content_reviewer.is_learning_reviewer(trusted.principal.employee_id,scope=path.scope):
            raise LearningServiceError("Learning reviewer assignment is not verified")
        reviewed=replace(path,status=LearningStatus.REVIEWED,reviewed_by=trusted.principal.employee_id,
            reviewed_at=self.clock(),version=path.version+1)
        with self.transaction_context():
            saved=self.repository.save("path",reviewed,expected_version=path.version)
            self._audit(trusted,saved,"path","path.reviewed",correlation_id)
        return saved

    def publish_path(self,context,path_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); path=self.repository.get("path",path_id)
        try:
            path.jurisdiction_context.require_determined()
        except ValueError as exc:
            raise LearningServiceError(str(exc)) from exc
        self._authorize(trusted,"path.publish",path.scope)
        if path.status!=LearningStatus.REVIEWED:
            raise LearningServiceError("Only independently reviewed learning paths may be published")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=path_id,scope=path.scope):
            raise LearningServiceError("Owner approval evidence is not verified for learning path")
        published=replace(path,status=LearningStatus.PUBLISHED,approval_ref=approval_ref,version=path.version+1)
        with self.transaction_context():
            saved=self.repository.save("path",published,expected_version=path.version)
            self._audit(trusted,saved,"path","path.published",correlation_id)
        return saved

    def assign_path(self,context,assignment:LearningAssignment,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"assignment.create",assignment.scope)
        if assignment.assigned_by!=trusted.principal.employee_id or assignment.status!=LearningAssignmentStatus.ASSIGNED:
            raise LearningServiceError("Learning assignment actor must match authenticated workforce manager")
        path=self.repository.get("path",assignment.path_ref)
        if path.scope!=assignment.scope or path.status!=LearningStatus.PUBLISHED:
            raise LearningServiceError("Only published learning paths may be assigned in exact scope")
        if not self.learner_directory.is_active_learner(assignment.learner_ref,
            learner_type=assignment.learner_type,scope=assignment.scope):
            raise LearningServiceError("Learner is not an active authorized workforce member")
        with self.transaction_context():
            saved=self.repository.create("assignment",assignment)
            self._audit(trusted,saved,"assignment","learning.assigned",correlation_id)
        return saved

    def start_assignment(self,context,assignment_id,*,correlation_id):
        trusted=self._trusted(context); assignment=self.repository.get("assignment",assignment_id)
        self._authorize(trusted,"assignment.start",assignment.scope)
        if trusted.principal.principal_id!=assignment.learner_ref and trusted.principal.employee_id!=assignment.learner_ref:
            raise LearningServiceError("Only the assigned learner may start the learning path")
        if assignment.status!=LearningAssignmentStatus.ASSIGNED:
            raise LearningServiceError("Only an Assigned learning path can be started")
        started=replace(assignment,status=LearningAssignmentStatus.IN_PROGRESS,version=assignment.version+1)
        with self.transaction_context():
            saved=self.repository.save("assignment",started,expected_version=assignment.version)
            self._audit(trusted,saved,"assignment","learning.started",correlation_id)
        return saved

    def record_assessment_result(self,context,assignment_id,module_id,*,evaluation_run_ref,correlation_id):
        trusted=self._trusted(context); assignment=self.repository.get("assignment",assignment_id)
        self._authorize(trusted,"assessment.evaluate",assignment.scope)
        if assignment.status!=LearningAssignmentStatus.IN_PROGRESS:
            raise LearningServiceError("Learner must start the assignment before assessment")
        if trusted.principal.employee_id!=assignment.learner_ref and trusted.principal.principal_id!=assignment.learner_ref:
            raise LearningServiceError("Only the assigned learner may submit an assessment run")
        path=self.repository.get("path",assignment.path_ref)
        if module_id not in path.module_refs:
            raise LearningServiceError("Module is not part of the assigned learning path")
        module=self.repository.get("module",module_id)
        assessment=self.repository.get("assessment",module.assessment_ref)
        if module.status!=LearningStatus.PUBLISHED or assessment.status!=LearningStatus.PUBLISHED:
            raise LearningServiceError("Published module and assessment are required")
        result_data=self.assessment_runner.verify_evaluation_run(
            evaluation_run_ref,assessment=assessment,learner_ref=assignment.learner_ref,
            assignment_id=assignment_id,module_id=module_id,scope=assignment.scope)
        if not isinstance(result_data,dict) or not isinstance(result_data.get("score"),Decimal):
            raise LearningServiceError("Verified evaluation run metadata is required")
        score=result_data["score"]
        evidence_refs=result_data.get("evidence_refs")
        evaluated_by=result_data.get("evaluated_by")
        evaluated_at=result_data.get("evaluated_at")
        if not isinstance(evidence_refs,tuple) or not evidence_refs or not all(
            isinstance(x,str) and x.strip() for x in evidence_refs):
            raise LearningServiceError("Evaluation evidence references are required")
        if not all(isinstance(x,str) and x.strip() for x in (evaluated_by,evaluated_at)):
            raise LearningServiceError("Evaluation actor and timestamp are required")
        passed=score>=assessment.passing_score
        result=LearningResult(
            result_id=evaluation_run_ref,assignment_id=assignment_id,module_id=module_id,
            assessment_id=assessment.assessment_id,learner_ref=assignment.learner_ref,
            scope=assignment.scope,evaluation_run_ref=evaluation_run_ref,score=score,
            passed=passed,evidence_refs=evidence_refs,evaluated_by=evaluated_by,
            evaluated_at=evaluated_at)
        existing=self.repository.list_for_scope("result",assignment.scope,limit=500)
        if len(existing)>=500:
            raise LearningServiceError("Learning result history limit reached; complete pagination is required")
        prior=[x for x in existing if x.assignment_id==assignment_id and x.module_id==module_id]
        if any(x.passed for x in prior):
            raise LearningServiceError("A passed module assessment cannot be repeated")
        if len(prior)>=assessment.max_attempts:
            raise LearningServiceError("Maximum assessment attempts have been reached")
        with self.transaction_context():
            saved=self.repository.create("result",result)
            self._audit(trusted,saved,"result","assessment.result_recorded",correlation_id)
            all_results=self.repository.list_for_scope("result",assignment.scope,limit=500)
            if len(all_results)>=500:
                raise LearningServiceError("Learning result history limit reached; complete pagination is required")
            module_results={ref:next((x for x in reversed(all_results)
                if x.assignment_id==assignment_id and x.module_id==ref and x.passed),None)
                for ref in path.module_refs}
            if all(module_results[ref] is not None for ref in path.module_refs):
                completed=replace(assignment,status=LearningAssignmentStatus.COMPLETED,
                    completed_at=self.clock(),completion_result_refs=tuple(module_results[x].result_id for x in path.module_refs),
                    version=assignment.version+1)
                self.repository.save("assignment",completed,expected_version=assignment.version)
                self._audit(trusted,completed,"assignment","learning.completed",correlation_id)
            elif not passed and len(prior)+1>=assessment.max_attempts:
                failed=replace(assignment,status=LearningAssignmentStatus.FAILED,
                    completed_at=self.clock(),completion_result_refs=(result.result_id,),
                    version=assignment.version+1)
                self.repository.save("assignment",failed,expected_version=assignment.version)
                self._audit(trusted,failed,"assignment","learning.failed_max_attempts",correlation_id)
        return saved

    def verify_assignment(self,context,assignment_id,*,correlation_id):
        trusted=self._trusted(context); assignment=self.repository.get("assignment",assignment_id)
        self._authorize(trusted,"assignment.verify",assignment.scope)
        if assignment.status!=LearningAssignmentStatus.COMPLETED or trusted.principal.employee_id in {assignment.learner_ref,assignment.assigned_by}:
            raise LearningServiceError("Learning completion requires independent reviewer")
        if not self.assignment_reviewer.is_qualified_reviewer(trusted.principal.employee_id,scope=assignment.scope):
            raise LearningServiceError("Learning completion reviewer is not qualified")
        if not self.assignment_reviewer.verify_completion(assignment.completion_result_refs,
            learner_ref=assignment.learner_ref,scope=assignment.scope):
            raise LearningServiceError("Learning completion evidence is not verified")
        verified=replace(assignment,status=LearningAssignmentStatus.VERIFIED,version=assignment.version+1)
        with self.transaction_context():
            saved=self.repository.save("assignment",verified,expected_version=assignment.version)
            self._audit(trusted,saved,"assignment","learning.verified",correlation_id)
        return saved

    def list_assignments(self,context,learner_ref,scope,*,purpose,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"learning.read",scope)
        if not isinstance(purpose,str) or not purpose.strip(): raise ValueError("Learning access purpose is required")
        if not self.learner_directory.is_known_learner(learner_ref,scope=scope):
            raise LearningServiceError("Learner identity is not verified for this scope")
        with self.transaction_context():
            records=self.repository.list_for_learner(learner_ref,scope,limit=500)
            self.audit_sink.record_learning_read(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,learner_ref=learner_ref,
                scope=scope,purpose=purpose,result_count=len(records),correlation_id=correlation_id)
        return records
